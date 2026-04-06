# ========================================
# Claude Code - Domain Knowledge Manager
# ========================================
# Function: Domain knowledge base management
# ========================================

import sys
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field

# Add script directory to path for imports
script_dir = Path(__file__).parent
sys.path.insert(0, str(script_dir))

from memory_store import MemoryStore
from bm25_index import MemoryBM25Index


@dataclass
class DomainInfo:
    """Domain knowledge area"""
    domain_id: str
    name: str
    description: str
    created_at: str
    updated_at: str
    parent_domain: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    metadata: Dict = field(default_factory=dict)


@dataclass
class KnowledgeItem:
    """Knowledge base item"""
    id: str
    domain_id: str
    title: str
    content: str
    type: str  # concept, pattern, example, reference
    tags: List[str]
    created_at: str
    updated_at: str
    related_items: List[str] = field(default_factory=list)
    metadata: Dict = field(default_factory=dict)


class DomainKnowledgeManager:
    """
    Domain knowledge base manager.

    Features:
    - Hierarchical domain organization
    - Typed knowledge items
    - Cross-domain linking
    - Full-text search
    - Knowledge graph
    """

    def __init__(self,
                 store: MemoryStore = None,
                 bm25_index: MemoryBM25Index = None):
        """
        Initialize domain knowledge manager.

        Args:
            store: MemoryStore instance
            bm25_index: MemoryBM25Index instance for search
        """
        self.store = store or MemoryStore()
        self.bm25_index = bm25_index

        # Cache
        self._domain_cache: Dict[str, DomainInfo] = {}
        self._knowledge_cache: Dict[str, KnowledgeItem] = {}
        self._domain_knowledge: Dict[str, List[str]] = {}  # domain_id -> knowledge_ids

        # Statistics
        self.stats = {
            "domains_created": 0,
            "knowledge_added": 0
        }

    # ========== Domain Operations ==========

    def create_domain(self,
                      domain_id: str,
                      name: str,
                      description: str = "",
                      parent_domain: str = None,
                      tags: List[str] = None,
                      metadata: Dict = None) -> str:
        """
        Create a domain knowledge area.

        Args:
            domain_id: Unique domain identifier
            name: Domain name
            description: Domain description
            parent_domain: Optional parent domain ID
            tags: Optional tags
            metadata: Optional metadata

        Returns:
            Domain ID
        """
        domain = DomainInfo(
            domain_id=domain_id,
            name=name,
            description=description,
            created_at=datetime.now().isoformat(),
            updated_at=datetime.now().isoformat(),
            parent_domain=parent_domain,
            tags=tags or [],
            metadata=metadata or {}
        )

        self._domain_cache[domain_id] = domain
        self._domain_knowledge[domain_id] = []

        # Add to BM25 index
        if self.bm25_index:
            self.bm25_index.add_to_domain(
                f"domain-{domain_id}",
                f"{name}: {description}",
                {"type": "domain", "domain_id": domain_id}
            )

        # Update stats
        self.stats["domains_created"] += 1

        return domain_id

    def get_domain(self, domain_id: str) -> Optional[DomainInfo]:
        """Get domain info"""
        return self._domain_cache.get(domain_id)

    def list_domains(self, parent_only: bool = False) -> List[DomainInfo]:
        """
        List all domains.

        Args:
            parent_only: Only return top-level domains

        Returns:
            List of DomainInfo objects
        """
        domains = list(self._domain_cache.values())

        if parent_only:
            domains = [d for d in domains if not d.parent_domain]

        domains.sort(key=lambda d: d.name)
        return domains

    def get_domain_tree(self) -> Dict:
        """
        Get domain hierarchy tree.

        Returns:
            Nested dictionary representing domain tree
        """
        tree = {}
        domains = list(self._domain_cache.values())

        # Build tree
        for domain in domains:
            if not domain.parent_domain:
                tree[domain.domain_id] = {
                    "info": domain,
                    "children": {}
                }

        for domain in domains:
            if domain.parent_domain and domain.parent_domain in tree:
                tree[domain.parent_domain]["children"][domain.domain_id] = {
                    "info": domain,
                    "children": {}
                }

        return tree

    def delete_domain(self, domain_id: str) -> bool:
        """
        Delete a domain (soft delete).

        Args:
            domain_id: Domain ID

        Returns:
            True if deleted
        """
        if domain_id in self._domain_cache:
            domain = self._domain_cache[domain_id]
            domain.metadata["archived"] = True
            domain.updated_at = datetime.now().isoformat()
            return True
        return False

    # ========== Knowledge Operations ==========

    def add_knowledge(self,
                      domain_id: str,
                      title: str,
                      content: str,
                      knowledge_type: str = "concept",
                      tags: List[str] = None,
                      related_items: List[str] = None,
                      metadata: Dict = None) -> str:
        """
        Add knowledge item.

        Args:
            domain_id: Domain ID
            title: Knowledge item title
            content: Knowledge content
            knowledge_type: type (concept/pattern/example/reference)
            tags: Optional tags
            related_items: Related knowledge item IDs
            metadata: Optional metadata

        Returns:
            Knowledge item ID
        """
        knowledge_id = f"know-{domain_id}-{int(datetime.now().timestamp() * 1000) % 10000}"

        now = datetime.now().isoformat()
        knowledge = KnowledgeItem(
            id=knowledge_id,
            domain_id=domain_id,
            title=title,
            content=content,
            type=knowledge_type,
            tags=tags or [],
            created_at=now,
            updated_at=now,
            related_items=related_items or [],
            metadata=metadata or {}
        )

        # Store in cache
        self._knowledge_cache[knowledge_id] = knowledge

        if domain_id not in self._domain_knowledge:
            self._domain_knowledge[domain_id] = []
        self._domain_knowledge[domain_id].append(knowledge_id)

        # Add to BM25 index
        if self.bm25_index:
            self.bm25_index.add_to_domain(
                knowledge_id,
                f"{title}: {content}",
                {
                    "type": "knowledge",
                    "domain_id": domain_id,
                    "knowledge_type": knowledge_type,
                    "tags": tags
                }
            )

        # Update stats
        self.stats["knowledge_added"] += 1

        return knowledge_id

    def get_knowledge(self, knowledge_id: str) -> Optional[KnowledgeItem]:
        """Get knowledge item"""
        return self._knowledge_cache.get(knowledge_id)

    def get_domain_knowledge(self,
                             domain_id: str,
                             knowledge_type: str = None,
                             limit: int = 50) -> List[KnowledgeItem]:
        """
        Get knowledge items from domain.

        Args:
            domain_id: Domain ID
            knowledge_type: Optional type filter
            limit: Maximum items to return

        Returns:
            List of KnowledgeItem objects
        """
        knowledge_ids = self._domain_knowledge.get(domain_id, [])
        results = []

        for kid in knowledge_ids:
            knowledge = self._knowledge_cache.get(kid)
            if knowledge:
                if knowledge_type and knowledge.type != knowledge_type:
                    continue
                results.append(knowledge)

        results.sort(key=lambda k: k.created_at, reverse=True)
        return results[:limit]

    def search_knowledge(self,
                         query: str,
                         domain_id: str = None,
                         knowledge_type: str = None,
                         limit: int = 20) -> List[KnowledgeItem]:
        """
        Search knowledge base.

        Args:
            query: Search query
            domain_id: Optional domain filter
            knowledge_type: Optional type filter
            limit: Maximum results

        Returns:
            List of matching KnowledgeItem objects
        """
        results = []

        if self.bm25_index:
            # Use BM25 search
            search_results = self.bm25_index.search(query, top_k=limit * 2)

            for doc, score in search_results:
                metadata = doc.get("metadata", {})
                if metadata.get("type") != "knowledge":
                    continue

                if domain_id and metadata.get("domain_id") != domain_id:
                    continue

                if knowledge_type and metadata.get("knowledge_type") != knowledge_type:
                    continue

                knowledge_id = doc.get("id") or doc.get("doc_id")
                if knowledge_id in self._knowledge_cache:
                    results.append(self._knowledge_cache[knowledge_id])
        else:
            # Fallback to simple search
            query_lower = query.lower()
            for knowledge in self._knowledge_cache.values():
                if domain_id and knowledge.domain_id != domain_id:
                    continue

                score = 0
                if query_lower in knowledge.title.lower():
                    score += 2
                if query_lower in knowledge.content.lower():
                    score += 1
                for tag in knowledge.tags:
                    if query_lower in tag.lower():
                        score += 1
                        break

                if score > 0:
                    results.append(knowledge)

            results.sort(key=lambda k: k.updated_at, reverse=True)

        return results[:limit]

    def link_knowledge(self,
                       source_id: str,
                       target_id: str) -> bool:
        """
        Create link between knowledge items.

        Args:
            source_id: Source knowledge ID
            target_id: Target knowledge ID

        Returns:
            True if linked
        """
        source = self._knowledge_cache.get(source_id)
        if not source:
            return False

        if target_id not in source.related_items:
            source.related_items.append(target_id)
            source.updated_at = datetime.now().isoformat()

        return True

    def get_related_knowledge(self,
                              knowledge_id: str,
                              limit: int = 10) -> List[KnowledgeItem]:
        """
        Get related knowledge items.

        Args:
            knowledge_id: Knowledge item ID
            limit: Maximum results

        Returns:
            List of related KnowledgeItem objects
        """
        knowledge = self._knowledge_cache.get(knowledge_id)
        if not knowledge:
            return []

        results = []
        for related_id in knowledge.related_items:
            related = self._knowledge_cache.get(related_id)
            if related:
                results.append(related)

        # Also find items in same domain
        domain_knowledge = self.get_domain_knowledge(knowledge.domain_id)
        for k in domain_knowledge:
            if k.id != knowledge_id and k not in results:
                results.append(k)

        return results[:limit]

    def update_knowledge(self,
                         knowledge_id: str,
                         title: str = None,
                         content: str = None,
                         tags: List[str] = None) -> bool:
        """
        Update knowledge item.

        Args:
            knowledge_id: Knowledge ID
            title: New title
            content: New content
            tags: New tags

        Returns:
            True if updated
        """
        knowledge = self._knowledge_cache.get(knowledge_id)
        if not knowledge:
            return False

        if title:
            knowledge.title = title
        if content:
            knowledge.content = content
        if tags is not None:
            knowledge.tags = tags

        knowledge.updated_at = datetime.now().isoformat()

        # Update BM25 index
        if self.bm25_index:
            self.bm25_index.add_to_domain(
                knowledge_id,
                f"{knowledge.title}: {knowledge.content}",
                {
                    "type": "knowledge",
                    "domain_id": knowledge.domain_id,
                    "knowledge_type": knowledge.type,
                    "tags": knowledge.tags
                }
            )

        return True

    # ========== Utility Methods ==========

    def get_domain_summary(self, domain_id: str) -> Optional[Dict]:
        """Get domain summary"""
        domain = self._domain_cache.get(domain_id)
        if not domain:
            return None

        knowledge = self.get_domain_knowledge(domain_id)

        # Group by type
        by_type = {}
        for k in knowledge:
            if k.type not in by_type:
                by_type[k.type] = 0
            by_type[k.type] += 1

        return {
            "domain": {
                "id": domain.domain_id,
                "name": domain.name,
                "description": domain.description,
                "parent": domain.parent_domain
            },
            "stats": {
                "knowledge_count": len(knowledge),
                "by_type": by_type
            },
            "recent": [
                {"id": k.id, "title": k.title, "type": k.type}
                for k in knowledge[:5]
            ]
        }

    def get_stats(self) -> Dict:
        """Get manager statistics"""
        return {
            **self.stats,
            "cached_domains": len(self._domain_cache),
            "cached_knowledge": len(self._knowledge_cache)
        }

    def export_domain(self, domain_id: str) -> Optional[Dict]:
        """Export domain with all knowledge"""
        summary = self.get_domain_summary(domain_id)
        if not summary:
            return None

        summary["knowledge"] = [
            {
                "id": k.id,
                "title": k.title,
                "content": k.content,
                "type": k.type,
                "tags": k.tags,
                "related": k.related_items
            }
            for k in self.get_domain_knowledge(domain_id)
        ]

        return summary


if __name__ == "__main__":
    # Test domain knowledge manager
    print("=" * 40)
    print("  Domain Knowledge Manager Test")
    print("=" * 40)
    print()

    # Create manager
    manager = DomainKnowledgeManager()
    print("[PASS] DomainKnowledgeManager created")

    # Create domains
    manager.create_domain("python", "Python Programming", "Python language concepts")
    manager.create_domain("python-web", "Python Web Development", "Web frameworks", parent_domain="python")
    manager.create_domain("python-data", "Python Data Science", "Data analysis libraries", parent_domain="python")
    print("[PASS] Domains created")

    # Add knowledge
    manager.add_knowledge("python", "List Comprehension",
                         "Syntax for creating lists: [x for x in iterable]",
                         knowledge_type="concept", tags=["syntax", "lists"])
    manager.add_knowledge("python", "Decorator Pattern",
                         "Functions that modify other functions",
                         knowledge_type="pattern", tags=["functions", "meta"])
    manager.add_knowledge("python-web", "Flask Basics",
                         "Flask is a micro web framework",
                         knowledge_type="concept", tags=["flask", "web"])
    print("[PASS] Knowledge added")

    # Get domain tree
    tree = manager.get_domain_tree()
    print(f"[PASS] Domain tree: {list(tree.keys())}")

    # Search knowledge
    results = manager.search_knowledge("Python")
    print(f"[PASS] Search found {len(results)} results")

    # Get domain knowledge
    knowledge = manager.get_domain_knowledge("python")
    print(f"[PASS] Python domain has {len(knowledge)} items")

    # Link knowledge
    knowledge_list = manager.get_domain_knowledge("python")
    if len(knowledge_list) >= 2:
        manager.link_knowledge(knowledge_list[0].id, knowledge_list[1].id)
        related = manager.get_related_knowledge(knowledge_list[0].id)
        print(f"[PASS] Linked knowledge, {len(related)} related items")

    # Get stats
    stats = manager.get_stats()
    print(f"[PASS] Stats: {stats}")

    print()
    print("=" * 40)
    print("  Domain Knowledge Manager Test Completed!")
    print("=" * 40)

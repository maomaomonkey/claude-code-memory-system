#!/usr/bin/env python3
# ========================================
# Claude Code - Memory CLI
# ========================================
# Function: Command-line interface for memory management
# ========================================

import sys
import json
import argparse
from pathlib import Path
from datetime import datetime

# Add script directory to path for imports
script_dir = Path(__file__).parent
sys.path.insert(0, str(script_dir))

from memory_store import MemoryStore
from working_memory import WorkingMemoryManager
from project_memory import ProjectMemoryManager
from domain_knowledge import DomainKnowledgeManager
from meta_memory import MetaMemoryManager
from memory_hook import MemoryHook


class MemoryCLI:
    """Command-line interface for memory management"""

    def __init__(self):
        """Initialize CLI"""
        self.store = MemoryStore()
        self.working_mgr = WorkingMemoryManager(self.store)
        self.project_mgr = ProjectMemoryManager(self.store)
        self.domain_mgr = DomainKnowledgeManager(self.store)
        self.meta_mgr = MetaMemoryManager(self.store)
        self.hook = MemoryHook(self.store)

    # ========== Session Commands ==========

    def session_list(self, args):
        """List all sessions"""
        sessions = self.working_mgr.list_sessions(limit=args.limit)

        if not sessions:
            print("No active sessions found.")
            return

        print(f"\n{'ID':<40} {'Messages':<10} {'Project':<20} {'Updated':<25}")
        print("-" * 95)

        for s in sessions:
            project = s.project_id or "-"
            print(f"{s.session_id:<40} {s.message_count:<10} {project:<20} {s.updated_at:<25}")

        print(f"\nTotal: {len(sessions)} session(s)")

    def session_create(self, args):
        """Create a new session"""
        tags = args.tags.split(",") if args.tags else []
        session_id = self.working_mgr.start_session(
            tags=tags,
            metadata={"purpose": args.purpose} if args.purpose else {}
        )
        print(f"Session created: {session_id}")

    def session_end(self, args):
        """End a session"""
        if self.working_mgr.end_session(args.session_id):
            print(f"Session ended: {args.session_id}")
        else:
            print(f"Session not found: {args.session_id}")

    def session_info(self, args):
        """Get session info"""
        snapshot = self.working_mgr.get_session(args.session_id)
        if snapshot:
            print(f"\nSession: {snapshot.session_id}")
            print(f"  Created:  {snapshot.created_at}")
            print(f"  Updated:  {snapshot.updated_at}")
            print(f"  Messages: {snapshot.message_count}")
            print(f"  Project:  {snapshot.project_id or '-'}")
            print(f"  Tags:     {', '.join(snapshot.tags) if snapshot.tags else '-'}")
        else:
            print(f"Session not found: {args.session_id}")

    def session_messages(self, args):
        """Get session messages"""
        messages = self.working_mgr.get_recent_messages(args.session_id, limit=args.limit)

        if not messages:
            print("No messages found.")
            return

        print(f"\n--- Messages ({len(messages)}) ---\n")
        for msg in messages:
            role = msg.get("role", "unknown")
            content = msg.get("content", "")[:200]
            print(f"[{role}] {content}")
            print()

    # ========== Project Commands ==========

    def project_list(self, args):
        """List all projects"""
        projects = self.project_mgr.list_projects(limit=args.limit)

        if not projects:
            print("No projects found.")
            return

        print(f"\n{'ID':<30} {'Name':<25} {'Memories':<10} {'Decisions':<10} {'Updated':<25}")
        print("-" * 100)

        for p in projects:
            print(f"{p.project_id:<30} {p.name:<25} {p.memory_count:<10} {p.decision_count:<10} {p.updated_at:<25}")

        print(f"\nTotal: {len(projects)} project(s)")

    def project_create(self, args):
        """Create a new project"""
        tags = args.tags.split(",") if args.tags else []
        project_id = self.project_mgr.create_project(
            args.project_id,
            args.path,
            args.name,
            tags=tags
        )
        print(f"Project created: {project_id}")

    def project_info(self, args):
        """Get project info"""
        summary = self.project_mgr.get_project_summary(args.project_id)

        if not summary:
            print(f"Project not found: {args.project_id}")
            return

        print(f"\nProject: {summary['project']['name']}")
        print(f"  ID:      {summary['project']['id']}")
        print(f"  Path:    {summary['project']['path']}")
        print(f"  Created: {summary['project']['created_at']}")
        print(f"  Tags:    {', '.join(summary['project']['tags']) if summary['project']['tags'] else '-'}")
        print(f"\nStats:")
        print(f"  Memories:  {summary['stats']['memory_count']}")
        print(f"  Decisions: {summary['stats']['decision_count']}")

        if summary['recent_memories']:
            print(f"\nRecent Memories:")
            for m in summary['recent_memories']:
                print(f"  - [{m['type']}] {m['content'][:50]}...")

        if summary['recent_decisions']:
            print(f"\nRecent Decisions:")
            for d in summary['recent_decisions']:
                print(f"  - {d['decision']}")

    def project_memories(self, args):
        """Get project memories"""
        memories = self.project_mgr.get_memories(
            args.project_id,
            mem_type=args.type,
            limit=args.limit
        )

        if not memories:
            print("No memories found.")
            return

        print(f"\n--- Memories ({len(memories)}) ---\n")
        for m in memories:
            print(f"[{m.type}] ({', '.join(m.tags)})")
            print(f"  {m.content[:200]}...")
            print()

    # ========== Domain Commands ==========

    def domain_list(self, args):
        """List all domains"""
        domains = self.domain_mgr.list_domains(parent_only=args.parents_only)

        if not domains:
            print("No domains found.")
            return

        print(f"\n{'ID':<25} {'Name':<30} {'Parent':<25}")
        print("-" * 80)

        for d in domains:
            parent = d.parent_domain or "-"
            print(f"{d.domain_id:<25} {d.name:<30} {parent:<25}")

        print(f"\nTotal: {len(domains)} domain(s)")

    def domain_tree(self, args):
        """Show domain tree"""
        tree = self.domain_mgr.get_domain_tree()
        self._print_tree(tree, indent=0)

    def _print_tree(self, tree, indent):
        """Print domain tree recursively"""
        for domain_id, node in tree.items():
            info = node["info"]
            print("  " * indent + f"{info.name} ({domain_id})")
            if node["children"]:
                self._print_tree(node["children"], indent + 1)

    def domain_knowledge(self, args):
        """Get domain knowledge"""
        knowledge = self.domain_mgr.get_domain_knowledge(
            args.domain_id,
            knowledge_type=args.type,
            limit=args.limit
        )

        if not knowledge:
            print("No knowledge found.")
            return

        print(f"\n--- Knowledge ({len(knowledge)}) ---\n")
        for k in knowledge:
            print(f"[{k.type}] {k.title}")
            print(f"  Tags: {', '.join(k.tags)}")
            print(f"  {k.content[:150]}...")
            print()

    def domain_add(self, args):
        """Add knowledge to domain"""
        tags = args.tags.split(",") if args.tags else []
        knowledge_id = self.domain_mgr.add_knowledge(
            args.domain_id,
            args.title,
            args.content,
            knowledge_type=args.type or "concept",
            tags=tags
        )
        print(f"Knowledge added: {knowledge_id}")

    # ========== Search Commands ==========

    def search(self, args):
        """Search across all memory layers"""
        results = {
            "working": [],
            "project": [],
            "domain": []
        }

        # Search working memory (via sessions)
        if args.include_working:
            sessions = self.working_mgr.search_sessions(args.query, limit=args.limit)
            results["working"] = sessions

        # Search project memories
        if args.include_project:
            # Search all projects
            for project in self.project_mgr.list_projects():
                memories = self.project_mgr.search_memories(
                    project.project_id,
                    args.query,
                    limit=args.limit
                )
                results["project"].extend(memories)

        # Search domain knowledge
        if args.include_domain:
            knowledge = self.domain_mgr.search_knowledge(
                args.query,
                limit=args.limit
            )
            results["domain"] = knowledge

        # Print results
        print(f"\n=== Search Results for '{args.query}' ===\n")

        if args.include_working and results["working"]:
            print(f"Working Memory ({len(results['working'])}):")
            for r in results["working"]:
                print(f"  Session {r['session_id']}: score={r['score']}")
            print()

        if args.include_project and results["project"]:
            print(f"Project Memory ({len(results['project'])}):")
            for m in results["project"]:
                print(f"  [{m.type}] {m.content[:100]}...")
            print()

        if args.include_domain and results["domain"]:
            print(f"Domain Knowledge ({len(results['domain'])}):")
            for k in results["domain"]:
                print(f"  [{k.type}] {k.title}")
            print()

    # ========== Stats Commands ==========

    def stats(self, args):
        """Show memory statistics"""
        stats = self.store.get_stats()
        working_stats = self.working_mgr.get_stats()
        project_stats = self.project_mgr.get_stats()
        domain_stats = self.domain_mgr.get_stats()
        meta_stats = self.meta_mgr.get_stats()

        print("\n=== Memory System Statistics ===\n")

        print("Working Memory:")
        print(f"  Active Sessions: {working_stats.get('active_sessions', 0)}")
        print(f"  Sessions Created: {working_stats.get('sessions_created', 0)}")
        print(f"  Messages Captured: {working_stats.get('messages_captured', 0)}")
        print()

        print("Project Memory:")
        print(f"  Projects: {project_stats.get('cached_projects', stats.get('projects', 0))}")
        print(f"  Memories: {project_stats.get('cached_memories', stats.get('memories', 0))}")
        print(f"  Decisions: {project_stats.get('cached_decisions', stats.get('decisions', 0))}")
        print()

        print("Domain Knowledge:")
        print(f"  Domains: {domain_stats.get('cached_domains', 0)}")
        print(f"  Knowledge Items: {domain_stats.get('cached_knowledge', 0)}")
        print()

        print("Meta Memory:")
        print(f"  Events Logged: {meta_stats.get('events_logged', stats.get('retrieval_logs', 0))}")
        print(f"  Strategies: {meta_stats.get('cached_strategies', 0)}")
        print(f"  Intent Patterns: {meta_stats.get('cached_patterns', 0)}")
        print()

        print("Overall:")
        print(f"  Total Sessions (all time): {stats.get('sessions', 0)}")
        print(f"  Total Context Entries: {stats.get('context_entries', 0)}")
        print(f"  Total Retrieval Logs: {stats.get('retrieval_logs', 0)}")

    def strategy_stats(self, args):
        """Show strategy performance"""
        strategies = self.meta_mgr.get_strategy_stats()

        if not strategies:
            print("No strategy stats available.")
            return

        print(f"\n{'Strategy':<20} {'Success':<10} {'Fail':<10} {'Rate':<10} {'Avg Time':<15}")
        print("-" * 65)

        for s in strategies:
            avg_time = f"{s.avg_duration_ms:.1f}ms" if s.avg_duration_ms > 0 else "-"
            rate = f"{s.success_rate:.1%}"
            print(f"{s.name:<20} {s.success_count:<10} {s.fail_count:<10} {rate:<10} {avg_time:<15}")

    # ========== Cleanup Commands ==========

    def cleanup(self, args):
        """Cleanup expired sessions"""
        count = self.working_mgr.cleanup_expired()
        print(f"Cleaned up {count} expired session(s).")

    def export_data(self, args):
        """Export memory data"""
        output = {
            "exported_at": datetime.now().isoformat(),
            "sessions": [],
            "projects": [],
            "domains": []
        }

        # Export sessions
        if args.include_sessions:
            for session in self.working_mgr.list_sessions(limit=100):
                data = self.working_mgr.export_session(session.session_id)
                if data:
                    output["sessions"].append(data)

        # Export projects
        if args.include_projects:
            for project in self.project_mgr.list_projects():
                data = self.project_mgr.export_project(project.project_id)
                if data:
                    output["projects"].append(data)

        # Export domains
        if args.include_domains:
            # Get all domain IDs
            for domain in self.domain_mgr.list_domains():
                data = self.domain_mgr.export_domain(domain.domain_id)
                if data:
                    output["domains"].append(data)

        # Write to file
        output_file = args.output or "memory_export.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(output, f, ensure_ascii=False, indent=2)

        print(f"Exported to: {output_file}")
        print(f"  Sessions:  {len(output['sessions'])}")
        print(f"  Projects:  {len(output['projects'])}")
        print(f"  Domains:   {len(output['domains'])}")

    # ========== Main ==========

    def run(self):
        """Run CLI"""
        parser = argparse.ArgumentParser(
            description="Claude Code Memory CLI",
            formatter_class=argparse.RawDescriptionHelpFormatter
        )

        subparsers = parser.add_subparsers(dest="command", help="Commands")

        # Session commands
        session_parser = subparsers.add_parser("session", help="Session management")
        session_sub = session_parser.add_subparsers(dest="subcommand")

        list_p = session_sub.add_parser("list", help="List sessions")
        list_p.add_argument("--limit", type=int, default=20)
        list_p.set_defaults(func=self.session_list)

        create_p = session_sub.add_parser("create", help="Create session")
        create_p.add_argument("--tags", type=str)
        create_p.add_argument("--purpose", type=str)
        create_p.set_defaults(func=self.session_create)

        end_p = session_sub.add_parser("end", help="End session")
        end_p.add_argument("session_id")
        end_p.set_defaults(func=self.session_end)

        info_p = session_sub.add_parser("info", help="Session info")
        info_p.add_argument("session_id")
        info_p.set_defaults(func=self.session_info)

        msgs_p = session_sub.add_parser("messages", help="Get messages")
        msgs_p.add_argument("session_id")
        msgs_p.add_argument("--limit", type=int, default=10)
        msgs_p.set_defaults(func=self.session_messages)

        # Project commands
        proj_parser = subparsers.add_parser("project", help="Project management")
        proj_sub = proj_parser.add_subparsers(dest="subcommand")

        list_p = proj_sub.add_parser("list", help="List projects")
        list_p.add_argument("--limit", type=int, default=20)
        list_p.set_defaults(func=self.project_list)

        create_p = proj_sub.add_parser("create", help="Create project")
        create_p.add_argument("project_id")
        create_p.add_argument("path")
        create_p.add_argument("--name", type=str)
        create_p.add_argument("--tags", type=str)
        create_p.set_defaults(func=self.project_create)

        info_p = proj_sub.add_parser("info", help="Project info")
        info_p.add_argument("project_id")
        info_p.set_defaults(func=self.project_info)

        mem_p = proj_sub.add_parser("memories", help="Get memories")
        mem_p.add_argument("project_id")
        mem_p.add_argument("--type", type=str)
        mem_p.add_argument("--limit", type=int, default=20)
        mem_p.set_defaults(func=self.project_memories)

        # Domain commands
        domain_parser = subparsers.add_parser("domain", help="Domain management")
        domain_sub = domain_parser.add_subparsers(dest="subcommand")

        list_p = domain_sub.add_parser("list", help="List domains")
        list_p.add_argument("--parents-only", action="store_true")
        list_p.set_defaults(func=self.domain_list)

        tree_p = domain_sub.add_parser("tree", help="Show domain tree")
        tree_p.set_defaults(func=self.domain_tree)

        know_p = domain_sub.add_parser("knowledge", help="Get knowledge")
        know_p.add_argument("domain_id")
        know_p.add_argument("--type", type=str)
        know_p.add_argument("--limit", type=int, default=20)
        know_p.set_defaults(func=self.domain_knowledge)

        add_p = domain_sub.add_parser("add", help="Add knowledge")
        add_p.add_argument("domain_id")
        add_p.add_argument("title")
        add_p.add_argument("content")
        add_p.add_argument("--type", type=str, default="concept")
        add_p.add_argument("--tags", type=str)
        add_p.set_defaults(func=self.domain_add)

        # Search command
        search_p = subparsers.add_parser("search", help="Search memory")
        search_p.add_argument("query")
        search_p.add_argument("--include-working", action="store_true", default=True)
        search_p.add_argument("--include-project", action="store_true", default=True)
        search_p.add_argument("--include-domain", action="store_true", default=True)
        search_p.add_argument("--limit", type=int, default=20)
        search_p.set_defaults(func=self.search)

        # Stats command
        stats_p = subparsers.add_parser("stats", help="Show statistics")
        stats_p.set_defaults(func=self.stats)

        strat_p = subparsers.add_parser("strategy-stats", help="Strategy performance")
        strat_p.set_defaults(func=self.strategy_stats)

        # Cleanup command
        clean_p = subparsers.add_parser("cleanup", help="Cleanup expired data")
        clean_p.set_defaults(func=self.cleanup)

        # Export command
        export_p = subparsers.add_parser("export", help="Export memory data")
        export_p.add_argument("--output", "-o", type=str)
        export_p.add_argument("--include-sessions", action="store_true", default=True)
        export_p.add_argument("--include-projects", action="store_true", default=True)
        export_p.add_argument("--include-domains", action="store_true", default=True)
        export_p.set_defaults(func=self.export_data)

        args = parser.parse_args()

        if not args.command:
            parser.print_help()
            return

        if hasattr(args, "func"):
            args.func(args)
        else:
            parser.print_help()


if __name__ == "__main__":
    cli = MemoryCLI()
    cli.run()

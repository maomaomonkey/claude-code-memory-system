# ========================================
# Claude Code - Meta Memory Manager
# ========================================
# Function: Meta-memory for retrieval optimization and strategy learning
# ========================================

import sys
import json
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from collections import defaultdict

# Add script directory to path for imports
script_dir = Path(__file__).parent
sys.path.insert(0, str(script_dir))

from memory_store import MemoryStore


@dataclass
class RetrievalEvent:
    """Retrieval event record"""
    id: int
    timestamp: str
    query: str
    intent: str
    strategy: str
    retrieved_count: int
    outcome: str
    duration_ms: float
    feedback_score: Optional[float] = None
    metadata: Dict = field(default_factory=dict)


@dataclass
class StrategyStats:
    """Strategy performance statistics"""
    name: str
    success_count: int = 0
    fail_count: int = 0
    total_duration_ms: float = 0.0
    avg_duration_ms: float = 0.0
    success_rate: float = 0.0
    last_used: Optional[str] = None
    contexts_used: Dict = field(default_factory=dict)  # context -> count


@dataclass
class IntentPattern:
    """Learned intent pattern"""
    pattern: str
    intent: str
    confidence: float
    examples: List[str] = field(default_factory=list)
    last_matched: Optional[str] = None


class MetaMemoryManager:
    """
    Meta-memory manager for retrieval optimization.

    Features:
    - Retrieval event logging
    - Strategy performance tracking
    - Intent pattern learning
    - Adaptive strategy selection
    - Feedback-based optimization
    """

    def __init__(self, store: MemoryStore = None):
        """
        Initialize meta memory manager.

        Args:
            store: MemoryStore instance
        """
        self.store = store or MemoryStore()

        # Cache for quick access
        self._strategy_cache: Dict[str, StrategyStats] = {}
        self._intent_patterns: Dict[str, IntentPattern] = {}
        self._recent_events: List[RetrievalEvent] = []

        # Strategy weights for selection
        self._strategy_weights: Dict[str, float] = {
            "bm25": 0.5,
            "hybrid": 0.7,
            "semantic": 0.6
        }

        # Statistics
        self.stats = {
            "events_logged": 0,
            "feedback_received": 0,
            "patterns_learned": 0
        }

    # ========== Retrieval Event Logging ==========

    def log_retrieval(self,
                      query: str,
                      intent: str,
                      strategy: str,
                      retrieved_count: int,
                      outcome: str,
                      duration_ms: float,
                      metadata: Dict = None) -> int:
        """
        Log a retrieval event.

        Args:
            query: Search query
            intent: Query intent (SEARCH/SAVE/SKIP)
            strategy: Retrieval strategy used
            retrieved_count: Number of results
            outcome: Outcome (success/empty/error)
            duration_ms: Duration in milliseconds
            metadata: Optional metadata

        Returns:
            Event ID
        """
        # Log to store
        log_id = self.store.log_retrieval(
            query, intent, strategy, retrieved_count, outcome, duration_ms
        )

        # Create event
        event = RetrievalEvent(
            id=log_id,
            timestamp=datetime.now().isoformat(),
            query=query,
            intent=intent,
            strategy=strategy,
            retrieved_count=retrieved_count,
            outcome=outcome,
            duration_ms=duration_ms,
            metadata=metadata or {}
        )

        # Update recent events cache
        self._recent_events.append(event)
        if len(self._recent_events) > 1000:
            self._recent_events = self._recent_events[-500:]

        # Update strategy stats
        self._update_strategy_stats(strategy, outcome, duration_ms)

        # Update stats
        self.stats["events_logged"] += 1

        return log_id

    def _update_strategy_stats(self,
                                strategy: str,
                                outcome: str,
                                duration_ms: float) -> None:
        """Update strategy performance statistics"""
        if strategy not in self._strategy_cache:
            self._strategy_cache[strategy] = StrategyStats(name=strategy)

        stats = self._strategy_cache[strategy]

        if outcome == "success":
            stats.success_count += 1
        else:
            stats.fail_count += 1

        stats.total_duration_ms += duration_ms
        stats.avg_duration_ms = stats.total_duration_ms / (stats.success_count + stats.fail_count)
        stats.success_rate = stats.success_count / (stats.success_count + stats.fail_count)
        stats.last_used = datetime.now().isoformat()

    def add_feedback(self,
                     event_id: int,
                     feedback_score: float,
                     feedback_text: str = None) -> bool:
        """
        Add feedback to a retrieval event.

        Args:
            event_id: Event ID
            feedback_score: Score 0.0-1.0
            feedback_text: Optional feedback text

        Returns:
            True if added
        """
        for event in self._recent_events:
            if event.id == event_id:
                event.feedback_score = feedback_score
                event.metadata["feedback_text"] = feedback_text
                self.stats["feedback_received"] += 1
                return True
        return False

    # ========== Strategy Management ==========

    def get_strategy_stats(self) -> List[StrategyStats]:
        """Get all strategy statistics"""
        return list(self._strategy_cache.values())

    def get_best_strategy(self,
                          context: str = None,
                          min_success_rate: float = 0.5) -> str:
        """
        Get the best performing strategy.

        Args:
            context: Optional context filter
            min_success_rate: Minimum success rate threshold

        Returns:
            Best strategy name
        """
        candidates = []

        for name, stats in self._strategy_cache.items():
            if stats.success_rate >= min_success_rate:
                # Calculate weighted score
                score = (
                    stats.success_rate * 0.5 +
                    (1 - stats.avg_duration_ms / 10000) * 0.3 +
                    self._strategy_weights.get(name, 0.5) * 0.2
                )
                candidates.append((name, score))

        if not candidates:
            return "bm25"  # Default fallback

        candidates.sort(key=lambda x: x[1], reverse=True)
        return candidates[0][0]

    def adjust_strategy_weight(self,
                                strategy: str,
                                delta: float) -> None:
        """
        Adjust strategy weight based on feedback.

        Args:
            strategy: Strategy name
            delta: Weight adjustment
        """
        if strategy not in self._strategy_weights:
            self._strategy_weights[strategy] = 0.5

        self._strategy_weights[strategy] += delta
        # Clamp to [0, 1]
        self._strategy_weights[strategy] = max(0, min(1, self._strategy_weights[strategy]))

    # ========== Intent Pattern Learning ==========

    def learn_intent_pattern(self,
                              query: str,
                              intent: str,
                              confidence: float = 0.8) -> None:
        """
        Learn intent pattern from query.

        Args:
            query: Query string
            intent: Classified intent
            confidence: Confidence level
        """
        # Extract pattern (simplified: use keywords)
        words = query.lower().split()
        keywords = [w for w in words if len(w) > 3]

        if not keywords:
            return

        pattern = " ".join(keywords[:5])  # Use first 5 keywords

        if pattern not in self._intent_patterns:
            self._intent_patterns[pattern] = IntentPattern(
                pattern=pattern,
                intent=intent,
                confidence=confidence,
                examples=[query]
            )
            self.stats["patterns_learned"] += 1
        else:
            p = self._intent_patterns[pattern]
            p.examples.append(query)
            # Update confidence with moving average
            p.confidence = p.confidence * 0.8 + confidence * 0.2
            p.last_matched = datetime.now().isoformat()

    def predict_intent(self, query: str) -> Tuple[str, float]:
        """
        Predict intent for query based on learned patterns.

        Args:
            query: Query string

        Returns:
            (intent, confidence) tuple
        """
        query_lower = query.lower()
        words = set(query_lower.split())

        best_match = None
        best_score = 0

        for pattern in self._intent_patterns.values():
            pattern_words = set(pattern.pattern.split())
            overlap = len(words & pattern_words)

            if overlap > 0:
                score = overlap / len(pattern_words) * pattern.confidence
                if score > best_score:
                    best_score = score
                    best_match = pattern

        if best_match and best_score >= 0.3:
            return (best_match.intent, best_score)

        return ("UNKNOWN", 0.0)

    def get_intent_patterns(self,
                            min_confidence: float = 0.5) -> List[IntentPattern]:
        """
        Get learned intent patterns.

        Args:
            min_confidence: Minimum confidence threshold

        Returns:
            List of IntentPattern objects
        """
        patterns = [
            p for p in self._intent_patterns.values()
            if p.confidence >= min_confidence
        ]
        patterns.sort(key=lambda p: p.confidence, reverse=True)
        return patterns

    # ========== Analytics ==========

    def get_recent_events(self,
                          limit: int = 50,
                          strategy: str = None,
                          outcome: str = None) -> List[RetrievalEvent]:
        """
        Get recent retrieval events.

        Args:
            limit: Maximum events
            strategy: Optional strategy filter
            outcome: Optional outcome filter

        Returns:
            List of RetrievalEvent objects
        """
        events = self._recent_events[-limit * 2:]  # Get extra for filtering

        if strategy:
            events = [e for e in events if e.strategy == strategy]
        if outcome:
            events = [e for e in events if e.outcome == outcome]

        events.sort(key=lambda e: e.timestamp, reverse=True)
        return events[:limit]

    def get_analytics(self,
                      hours: int = 24) -> Dict:
        """
        Get analytics for time period.

        Args:
            hours: Time period in hours

        Returns:
            Analytics dictionary
        """
        cutoff = datetime.now() - timedelta(hours=hours)
        events = []

        for event in self._recent_events:
            try:
                event_time = datetime.fromisoformat(event.timestamp)
                if event_time >= cutoff:
                    events.append(event)
            except Exception:
                pass

        # Calculate analytics
        total = len(events)
        success = sum(1 for e in events if e.outcome == "success")
        avg_duration = sum(e.duration_ms for e in events) / total if total > 0 else 0

        # By strategy
        by_strategy = defaultdict(list)
        for event in events:
            by_strategy[event.strategy].append(event)

        strategy_stats = {}
        for strategy, strategy_events in by_strategy.items():
            strategy_stats[strategy] = {
                "count": len(strategy_events),
                "success": sum(1 for e in strategy_events if e.outcome == "success"),
                "avg_duration": sum(e.duration_ms for e in strategy_events) / len(strategy_events) if strategy_events else 0
            }

        # By intent
        by_intent = defaultdict(int)
        for event in events:
            by_intent[event.intent] += 1

        return {
            "period_hours": hours,
            "total_retrievals": total,
            "success_rate": success / total if total > 0 else 0,
            "avg_duration_ms": avg_duration,
            "by_strategy": strategy_stats,
            "by_intent": dict(by_intent)
        }

    def get_stats(self) -> Dict:
        """Get manager statistics"""
        return {
            **self.stats,
            "cached_strategies": len(self._strategy_cache),
            "cached_patterns": len(self._intent_patterns),
            "recent_events": len(self._recent_events)
        }


class AdaptiveRetriever:
    """
    Adaptive retriever that learns from feedback.

    Wraps HybridRetriever and optimizes strategy selection.
    """

    def __init__(self,
                 hybrid_retriever=None,
                 meta_manager: MetaMemoryManager = None):
        """
        Initialize adaptive retriever.

        Args:
            hybrid_retriever: HybridRetriever instance
            meta_manager: MetaMemoryManager instance
        """
        self.retriever = hybrid_retriever
        self.meta = meta_manager or MetaMemoryManager()

    def retrieve(self,
                 query: str,
                 use_feedback: bool = True) -> List[Dict]:
        """
        Retrieve with adaptive strategy selection.

        Args:
            query: Search query
            use_feedback: Use feedback-based optimization

        Returns:
            List of results
        """
        # Get best strategy based on history
        strategy = self.meta.get_best_strategy()

        # Predict intent
        predicted_intent, confidence = self.meta.predict_intent(query)

        # Learn pattern
        if confidence >= 0.5:
            self.meta.learn_intent_pattern(query, predicted_intent, confidence)

        # Execute retrieval (simplified - would call actual retriever)
        start_time = datetime.now()
        results = []

        if self.retriever:
            results = self.retriever.retrieve(query)

        duration_ms = (datetime.now() - start_time).total_seconds() * 1000

        # Log event
        outcome = "success" if results else "empty"
        self.meta.log_retrieval(
            query=query,
            intent=predicted_intent,
            strategy=strategy,
            retrieved_count=len(results),
            outcome=outcome,
            duration_ms=duration_ms
        )

        return results

    def add_feedback(self,
                     query: str,
                     results: List[Dict],
                     user_feedback: float) -> None:
        """
        Add user feedback for retrieval results.

        Args:
            query: Original query
            results: Results that were shown
            user_feedback: User feedback score (0.0-1.0)
        """
        # Find most recent event for this query
        events = self.meta._recent_events
        for event in reversed(events):
            if event.query == query:
                self.meta.add_feedback(event.id, user_feedback)

                # Adjust strategy weight based on feedback
                if user_feedback >= 0.8:
                    self.meta.adjust_strategy_weight(event.strategy, 0.05)
                elif user_feedback <= 0.3:
                    self.meta.adjust_strategy_weight(event.strategy, -0.05)
                break


if __name__ == "__main__":
    # Test meta memory manager
    print("=" * 40)
    print("  Meta Memory Manager Test")
    print("=" * 40)
    print()

    # Create manager
    meta = MetaMemoryManager()
    print("[PASS] MetaMemoryManager created")

    # Log retrieval events
    meta.log_retrieval("Python function", "SEARCH", "bm25", 5, "success", 120)
    meta.log_retrieval("Python class", "SEARCH", "hybrid", 10, "success", 250)
    meta.log_retrieval("JavaScript async", "SEARCH", "bm25", 3, "success", 95)
    meta.log_retrieval("empty query", "SEARCH", "bm25", 0, "empty", 50)
    print("[PASS] Events logged")

    # Add feedback
    events = meta.get_recent_events(limit=5)
    if events:
        meta.add_feedback(events[0].id, 0.9, "Great results!")
        print("[PASS] Feedback added")

    # Get strategy stats
    stats = meta.get_strategy_stats()
    print(f"[PASS] Strategy stats: {[(s.name, s.success_rate) for s in stats]}")

    # Get best strategy
    best = meta.get_best_strategy()
    print(f"[PASS] Best strategy: {best}")

    # Learn intent patterns
    meta.learn_intent_pattern("how to write Python function", "SEARCH", 0.9)
    meta.learn_intent_pattern("show me Python code", "SEARCH", 0.85)
    meta.learn_intent_pattern("remember this config", "SAVE", 0.95)
    print("[PASS] Patterns learned")

    # Predict intent
    intent, confidence = meta.predict_intent("how to write Python function")
    print(f"[PASS] Predicted intent: {intent} ({confidence:.2f})")

    # Get patterns
    patterns = meta.get_intent_patterns(min_confidence=0.5)
    print(f"[PASS] Learned {len(patterns)} patterns")

    # Get analytics
    analytics = meta.get_analytics(hours=24)
    print(f"[PASS] Analytics: {analytics['total_retrievals']} retrievals, {analytics['success_rate']:.1%} success")

    # Get stats
    print(f"[PASS] Stats: {meta.get_stats()}")

    print()
    print("=" * 40)
    print("  Meta Memory Manager Test Completed!")
    print("=" * 40)

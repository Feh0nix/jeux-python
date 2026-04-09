"""
Système d'événements découplé pour communication entre modules.
"""
from typing import Callable, Dict, List, Any
from enum import Enum, auto


class EventType(Enum):
    """Types d'événements du jeu."""
    # Système
    STATE_CHANGED = auto()
    GAME_PAUSED = auto()
    GAME_RESUMED = auto()
    
    # Joueur
    PLAYER_MOVED = auto()
    PLAYER_JUMPED = auto()
    PLAYER_LANDED = auto()
    PLAYER_DAMAGED = auto()
    PLAYER_DIED = auto()
    PLAYER_ABILITY_UNLOCKED = auto()
    
    # Ressources
    RESOURCE_COLLECTED = auto()
    RESOURCE_SPENT = auto()
    
    # Combat
    ENEMY_KILLED = auto()
    BOSS_DEFEATED = auto()
    
    # Base
    BUILDING_PLACED = auto()
    BUILDING_UPGRADED = auto()
    RESEARCH_COMPLETED = auto()


class Event:
    """Conteneur d'événement avec données."""
    
    def __init__(self, event_type: EventType, data: Dict[str, Any] = None):
        self.type = event_type
        self.data = data or {}


class EventManager:
    """
    Gestionnaire d'événements singleton.
    Permet communication découplée entre systèmes.
    """
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._listeners: Dict[EventType, List[Callable]] = {event_type: [] for event_type in EventType}
        return cls._instance
    
    def subscribe(self, event_type: EventType, callback: Callable[[Event], None]) -> None:
        """S'abonne à un type d'événement."""
        if callback not in self._listeners[event_type]:
            self._listeners[event_type].append(callback)
    
    def unsubscribe(self, event_type: EventType, callback: Callable[[Event], None]) -> None:
        """Se désabonne d'un type d'événement."""
        if callback in self._listeners[event_type]:
            self._listeners[event_type].remove(callback)
    
    def emit(self, event_type: EventType, data: Dict[str, Any] = None) -> None:
        """Émet un événement vers tous les abonnés."""
        event = Event(event_type, data)
        for callback in self._listeners[event_type]:
            callback(event)
    
    def clear(self) -> None:
        """Efface tous les abonnés."""
        for event_type in EventType:
            self._listeners[event_type].clear()

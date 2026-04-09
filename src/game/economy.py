"""
Système d'économie et de ressources.
Gère: Or, Énergie, Émeraudes, et autres ressources collectables.
"""
from dataclasses import dataclass, field
from typing import Dict, Callable, List
from enum import Enum, auto


class ResourceType(Enum):
    """Types de ressources du jeu."""
    GOLD = auto()      # Or - construction, améliorations
    ENERGY = auto()    # Énergie - compétences spéciales
    EMERALD = auto()   # Émeraudes - recherches avancées
    STONE = auto()     # Pierre - fortifications


@dataclass
class ResourceDrop:
    """Définition d'un drop de ressource."""
    resource_type: ResourceType
    min_amount: int
    max_amount: int
    chance: float = 1.0  # Probabilité (0.0 - 1.0)


@dataclass
class ResourceInventory:
    """
    Inventaire de ressources du joueur.
    Gestion simple avec des dictionnaires.
    """
    resources: Dict[ResourceType, int] = field(default_factory=dict)
    max_energy: int = 100
    
    def __post_init__(self):
        """Initialise les ressources à 0 si non définies."""
        for rt in ResourceType:
            if rt not in self.resources:
                self.resources[rt] = 0
    
    def add(self, resource_type: ResourceType, amount: int) -> int:
        """
        Ajoute des ressources. Retourne le montant réellement ajouté.
        L'énergie est plafonnée par max_energy.
        """
        if amount <= 0:
            return 0
        
        if resource_type == ResourceType.ENERGY:
            # Énergie plafonnée
            current = self.resources[resource_type]
            can_add = min(amount, self.max_energy - current)
            self.resources[resource_type] = current + can_add
            return can_add
        else:
            # Autres ressources sans limite
            self.resources[resource_type] += amount
            return amount
    
    def remove(self, resource_type: ResourceType, amount: int) -> bool:
        """
        Retire des ressources. Retourne True si assez de ressources.
        """
        if self.resources[resource_type] >= amount:
            self.resources[resource_type] -= amount
            return True
        return False
    
    def get(self, resource_type: ResourceType) -> int:
        """Retourne la quantité d'une ressource."""
        return self.resources.get(resource_type, 0)
    
    def has_enough(self, resource_type: ResourceType, amount: int) -> bool:
        """Vérifie si assez de ressources."""
        return self.get(resource_type) >= amount
    
    def can_afford(self, costs: Dict[ResourceType, int]) -> bool:
        """Vérifie si peut payer plusieurs coûts."""
        for resource_type, amount in costs.items():
            if not self.has_enough(resource_type, amount):
                return False
        return True
    
    def pay(self, costs: Dict[ResourceType, int]) -> bool:
        """Paie plusieurs coûts. Retourne False si insuffisant."""
        if not self.can_afford(costs):
            return False
        for resource_type, amount in costs.items():
            self.remove(resource_type, amount)
        return True


class EconomyManager:
    """
    Gestionnaire global de l'économie.
    Singleton pour accès depuis n'importe où.
    """
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance
    
    def _init(self):
        """Initialisation."""
        self.inventory = ResourceInventory()
        self._listeners: List[Callable] = []
    
    def add_listener(self, callback: Callable[[ResourceType, int, int], None]) -> None:
        """
        Ajoute un listener pour les changements de ressources.
        callback(resource_type, old_amount, new_amount)
        """
        self._listeners.append(callback)
    
    def _notify(self, resource_type: ResourceType, old_amount: int, new_amount: int) -> None:
        """Notifie les listeners d'un changement."""
        for listener in self._listeners:
            listener(resource_type, old_amount, new_amount)
    
    def add_resource(self, resource_type: ResourceType, amount: int) -> int:
        """Ajoute des ressources et notifie."""
        old = self.inventory.get(resource_type)
        added = self.inventory.add(resource_type, amount)
        if added > 0:
            self._notify(resource_type, old, old + added)
        return added
    
    def remove_resource(self, resource_type: ResourceType, amount: int) -> bool:
        """Retire des ressources et notifie."""
        old = self.inventory.get(resource_type)
        success = self.inventory.remove(resource_type, amount)
        if success:
            self._notify(resource_type, old, old - amount)
        return success
    
    def get_resource(self, resource_type: ResourceType) -> int:
        """Retourne la quantité d'une ressource."""
        return self.inventory.get(resource_type)
    
    def has_enough(self, resource_type: ResourceType, amount: int) -> bool:
        """Vérifie si assez d'une ressource."""
        return self.inventory.has_enough(resource_type, amount)
    
    def can_afford(self, costs: Dict[ResourceType, int]) -> bool:
        """Vérifie si peut payer plusieurs coûts."""
        return self.inventory.can_afford(costs)
    
    def get_all_resources(self) -> Dict[ResourceType, int]:
        """Retourne toutes les ressources."""
        return dict(self.inventory.resources)
    
    def clear(self) -> None:
        """Réinitialise les ressources."""
        for rt in ResourceType:
            self.inventory.resources[rt] = 0


# Tables de drops par type d'ennemi
ENEMY_DROPS = {
    "grunt": [
        ResourceDrop(ResourceType.GOLD, 5, 15, 1.0),
        ResourceDrop(ResourceType.ENERGY, 1, 3, 0.7),
    ],
    "guard": [
        ResourceDrop(ResourceType.GOLD, 10, 25, 1.0),
        ResourceDrop(ResourceType.ENERGY, 2, 5, 0.8),
        ResourceDrop(ResourceType.STONE, 1, 5, 0.5),
    ],
    "elite": [
        ResourceDrop(ResourceType.GOLD, 25, 50, 1.0),
        ResourceDrop(ResourceType.ENERGY, 5, 10, 0.9),
        ResourceDrop(ResourceType.EMERALD, 1, 2, 0.3),
    ],
    "boss": [
        ResourceDrop(ResourceType.GOLD, 100, 200, 1.0),
        ResourceDrop(ResourceType.ENERGY, 20, 40, 1.0),
        ResourceDrop(ResourceType.EMERALD, 3, 5, 1.0),
    ],
}


def get_drops_for_enemy(enemy_type: str) -> List[ResourceDrop]:
    """Retourne les drops pour un type d'ennemi."""
    return ENEMY_DROPS.get(enemy_type, ENEMY_DROPS["grunt"])


def format_resource_name(resource_type: ResourceType) -> str:
    """Retourne le nom formaté d'une ressource."""
    names = {
        ResourceType.GOLD: "Or",
        ResourceType.ENERGY: "Énergie",
        ResourceType.EMERALD: "Émeraude",
        ResourceType.STONE: "Pierre",
    }
    return names.get(resource_type, "Inconnu")


def format_resource_amount(amount: int) -> str:
    """Formate un montant de ressource (K, M pour grands nombres)."""
    if amount >= 1_000_000:
        return f"{amount // 1_000_000}M"
    elif amount >= 1_000:
        return f"{amount // 1_000}K"
    return str(amount)

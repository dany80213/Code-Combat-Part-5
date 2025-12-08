from random import randint
import json
from weapon import Weapon
from potion import Potion

class Player:
    def __init__(self, name: str, max_health: int, strength: int, dexterity: int):
        self.__name = name
        if max_health <= 0 or strength <= 0 or dexterity <= 0:
            raise ValueError("max_health, strength, and dexterity must be greater than 0.")
        self.__max_health = max_health 
        self.__health = self.__max_health
        self.__strength = strength
        self.__dexterity = dexterity 
        self.__weapon = None
        self.__buffs = list()
        self.__potions = list()

    @property
    def name(self):
        return self.__name

    @property
    def max_health(self):
        return self.__max_health

    @property
    def health(self):
        return self.__health

    @health.setter
    def health(self, info):
        if not isinstance(info, tuple) or len(info) != 2:
            raise TypeError("Formato non valido per la modifica della salute. Atteso: (amount, source).")
        
        amount, source = info

        if not isinstance(source, Potion):
            raise TypeError("La salute può essere modificata solo tramite un oggetto Potion.")
        
        if not isinstance(amount, int):
            raise TypeError("La quantità deve essere un intero.")

        self.__health = max(0, min(self.__max_health, self.__health + amount))

    @property
    def strength(self):
        return self.__strength
    
    @strength.setter
    def strength(self, value):
        if not isinstance(value, int):
            raise TypeError("La forza deve essere un intero.")
        if value < 0:
            raise ValueError("La forza non può essere negativa.")
        self.__strength = value
    
    @property
    def dexterity(self):
        return self.__dexterity

    @dexterity.setter
    def dexterity(self, value):
        if not isinstance(value, int):
            raise TypeError("La destrezza deve essere un intero.")
        if value < 0:
            raise ValueError("La destrezza non può essere negativa.")
        self.__dexterity = value

    @property
    def weapon(self):
        return self.__weapon
    
    @property
    def potions(self):
        return self.__potions
    
    @potions.setter
    def potions(self,new_el):
        if not isinstance(new_el, Potion):
            raise TypeError("L'elemento non è un'instanza di Potion.")
        if len(self.__potions) >= 3:
            raise ValueError("Impossibile aggiungere la pozione, quantità massima raggiunta.")
        self.__potions.append(new_el)

    def get_weapons(self):
        try:
            with open("weapon.json", "r") as file:
                weapons_data = json.load(file)
        except FileNotFoundError:
            raise FileNotFoundError("The weapon.json file is missing.")
            
        weapon_type = "ranged" if self.__dexterity > self.__strength else "melee"
        filtered_weapons = [
            Weapon(
                name=info["name"],
                min_damage= info["min_damage"],
                max_damage= info["max_damage"],
                type= info["type"],
            )
            for info in weapons_data if info["type"] == weapon_type
        ]
        return filtered_weapons
    
    @weapon.setter
    def weapon(self, weapon: Weapon) -> None:

        if not (hasattr(weapon,"get_damage") and callable(getattr(weapon,"get_damage"))):
            raise TypeError("Object not equipable")
        
        if not hasattr(weapon, "type"):
            raise TypeError("Object not equipable")
        
        self.__weapon = weapon

    @property
    def buffs(self):
        return self.__buffs

    def modifier(self, value: int) -> int:
        return (value - 10) // 2
    
    def is_alive(self) -> bool:
        return self.__health > 0 
    
    def __take(self, damage: int) -> int:
        if not isinstance(damage, int):
            raise TypeError("Damage must be an integer.")
        if damage < 0:
            raise ValueError("Damage cannot be negative.")
        
        self.__health = max(0, self.__health - damage)
    
    def attack(self, enemy: "Player") -> tuple:
        if not isinstance(enemy, Player):
            raise TypeError("Enemy must be a Player instance.")

        if self.__weapon is None:
            enemy.__take(1)
            return 1, None, None
        
        modifier_value = self.__dexterity if self.__weapon.type == "ranged" else self.__strength
        modifier  = "DEX" if self.__weapon.type == "ranged" else "STR"
        damage = self.__weapon.get_damage() + self.modifier(modifier_value)
        enemy.__take(damage)
        return damage, modifier, modifier_value
    
    def tick_buffs(self):
        for buff in self.__buffs[:]:
            if buff[2] > 0:
                buff[2] -= 1
            else:
                # buff = [stat, amount, duration]; alla scadenza rimuovi l'effetto
                current = getattr(self, buff[0])
                setattr(self, buff[0], current - buff[1])
                self.__buffs.remove(buff)
    
    def __calculate_damage(self):
        weapon_damage = self.__weapon.min_damage
        modifier_value = self.__dexterity if self.__weapon.type == "ranged" else self.__strength
        return weapon_damage + self.modifier(modifier_value)
    
    def __add_buff(self,stat:str,amount:int,duration:int):
        if not isinstance(stat, str) or not isinstance(amount, int) or not isinstance(duration, int):
            raise TypeError("Invalid buff parameters.")
        self.__buffs.append([stat,amount,duration])

    def get_state_dict(self):
        weapon_state = None
        if self.__weapon:
            weapon_state = {
                "name": self.__weapon.name,
                "min_damage": self.__weapon.min_damage,
                "max_damage": self.__weapon.max_damage,
                "type": self.__weapon.type
            }

        potions_state = []
        for p in self.__potions:
            potions_state.append({
                "name": p.name,
                "effect": p.effect,
                "amount": p.amount,
                "duration": p.duration
            })

        return {
            "name": self.__name,
            "max_health": self.__max_health,
            "health": self.__health,
            "strength": self.__strength,
            "dexterity": self.__dexterity,
            "weapon": weapon_state,
            "buffs": self.__buffs,
            "potions": potions_state
        }
    
    def use_potion(self,p:"Potion") -> dict:
        if not isinstance(p, Potion):
            raise TypeError("Invalid potion.")
        if p not in self.__potions:
            raise ValueError("Potion not in inventory.")
        p.apply_to(self)
        self.__potions.remove(p)

    def should_use_potion(self,enemy: "Player"):
        if not isinstance(enemy, Player):
            raise TypeError("Enemy must be a Player instance.")

        potions_used = list()

        if getattr(enemy, "weapon", None) and hasattr(enemy.weapon, "min_damage") and hasattr(enemy.weapon, "max_damage"):
            danno_atteso = (enemy.weapon.min_damage + enemy.weapon.max_damage) / 2
        else:
            danno_atteso = 1 

        if any(pz.effect == "heal" for pz in self.__potions):
            healing_potions = [potion for potion in self.__potions if potion.effect == "heal"]
            if healing_potions:
                best_potion = max(healing_potions, key=lambda x :x.amount)
                if self.__health < ((35*self.__max_health)/100) or best_potion.amount + self.__health <= danno_atteso:
                    potions_used.append(best_potion)
                    self.use_potion(best_potion)

        buffs_potions = [potion for potion in self.__potions if potion.effect in ['buff_str','buff_dex']]
        if buffs_potions:
            best_potion = max(buffs_potions, key=lambda x: x.amount) 
            if not self.__buffs and enemy.__health >= ((50*enemy.__max_health)/100):
                potions_used.append(best_potion)
                self.use_potion(best_potion)
                effect = "dexterity" if best_potion.effect == "buff_dex" else "strength"
                self.__add_buff(effect,best_potion.amount,best_potion.duration)

        return potions_used

    def __str__(self):
        return (f"{self.__name} (HP:{self.__health}/{self.__max_health})")

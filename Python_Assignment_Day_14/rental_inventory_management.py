from collections import deque
from functools import total_ordering
from typing import Generic, TypeVar
from dataclasses import dataclass

T = TypeVar("T")


# --- 4. Generic Repository[T] ---
class Repository(Generic[T]):
    """A reusable storage class that works for any type (Product, Supplier, etc.)."""
    def __init__(self):
        self._items: dict[str, T] = {}

    def add(self, key: str, item: T) -> None:
        self._items[key] = item

    def get(self, key: str) -> T | None:
        return self._items.get(key)

    def remove(self, key: str) -> None:
        self._items.pop(key, None)

    def list_all(self) -> list[T]:
        return list(self._items.values())


# --- 2. Product Class with @total_ordering ---
@total_ordering
@dataclass
class Product:
    sku: str
    name: str
    category: str
    stock: int
    price: float

    # We only need to write __eq__ and __lt__; @total_ordering generates <=, >, >=
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Product):
            return NotImplemented
        return (self.category, -self.stock, self.name) == (other.category, -other.stock, other.name)

    def __lt__(self, other: "Product") -> bool:
        return (self.category, -self.stock, self.name) < (other.category, -other.stock, other.name)


@dataclass
class Supplier:
    supplier_id: str
    name: str
    city: str


# --- 1 & 3. Inventory Manager (dict + deque) ---
class InventoryManager:
    def __init__(self, low_stock_threshold: int = 10):
        self.inventory: dict[str, Product] = {}
        self.low_stock_threshold = low_stock_threshold
        self.activity_log: deque[str] = deque(maxlen=10)  # Automatically keeps only last 10!

    def add_product(self, product: Product) -> None:
        self.inventory[product.sku] = product
        self.activity_log.append(f"ADDED {product.sku} (qty={product.stock})")

    def update_stock(self, sku: str, new_stock: int) -> None:
        if sku in self.inventory:
            self.inventory[sku].stock = new_stock
            self.activity_log.append(f"UPDATED {sku} -> qty={new_stock}")

    def remove_product(self, sku: str) -> None:
        if sku in self.inventory:
            del self.inventory[sku]
            self.activity_log.append(f"REMOVED {sku}")

    def get_low_stock(self) -> list[Product]:
        return [p for p in self.inventory.values() if p.stock < self.low_stock_threshold]


# --- Demonstration ---
manager = InventoryManager(low_stock_threshold=10)
products = [
    Product("SKU01", "Mouse", "Electronics", 25, 599.0),
    Product("SKU02", "Keyboard", "Electronics", 5, 1299.0),
    Product("SKU03", "Notebook", "Stationery", 50, 80.0),
    Product("SKU04", "Pen Pack", "Stationery", 8, 120.0),
]

for p in products:
    manager.add_product(p)

# Generate more than 10 movements to prove deque keeps only the last 10
for qty in range(1, 9):
    manager.update_stock("SKU01", 25 + qty)

print("Low Stock Items:", [(p.sku, p.name, p.stock) for p in manager.get_low_stock()])

# Sorting with tuple key
sorted_by_key = sorted(
    manager.inventory.values(),
    key=lambda p: (p.category, -p.stock, p.name)
)
print("\nSorted Products (Category, Stock Desc, Name):")
for p in sorted_by_key:
    print(f"  {p.category:<12} | Stock: {p.stock:<3} | {p.name}")

# Using @total_ordering directly
print("\nIs Keyboard < Mouse (based on total_ordering)?", products[1] < products[0])
print("Is Keyboard <= Mouse?", products[1] <= products[0])

# Activity log (only last 10 items)
print(f"\nRecent Activity Log (len={len(manager.activity_log)}):")
for entry in manager.activity_log:
    print(" ", entry)

# Using Generic Repository for both Product and Supplier
product_repo = Repository[Product]()
product_repo.add("SKU01", products[0])

supplier_repo = Repository[Supplier]()
supplier_repo.add("SUP1", Supplier("SUP1", "TechDistributors", "Chennai"))
print("\nGeneric Repo Supplier:", supplier_repo.get("SUP1"))

# --- 5. Integer Caching: `is` vs `==` ---
a, b = 100, 100
x, y = 1000, int("1000")  # Created separately at runtime

print("\n--- Integer Caching Demo ---")
print(f"100 == 100: {a == b}, 100 is 100: {a is b}")        # True, True (cached)
print(f"1000 == 1000: {x == y}, 1000 is 1000: {x is y}")  # True, False (different objects)
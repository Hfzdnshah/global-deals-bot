from dataclasses import dataclass, field, asdict


@dataclass
class Deal:
    id: str
    title: str
    url: str                 # affiliate link
    image: str = ""
    price: float = 0.0
    original_price: float = 0.0
    currency: str = "USD"
    discount: int = 0        # percent
    rating: float = 0.0      # percent positive, 0-100
    sales: int = 0
    source: str = ""
    caption: str = ""        # filled by AI
    card: str = ""           # docs-relative path of a drawn card when there is no photo
    tags: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

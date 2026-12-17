"""Turn the course's 200 orders into Berlin winter storybook orders for Homework 3.

Each child gets one illustration: they play with the first gift on their wishlist at a Berlin
spot in the snow. The worker's text step copies wish, greeting and prompt from the CSV, and
Sana draws the prompt, so every field is written here. Two extra columns, gift and scene, feed
the judge's brief; the worker ignores them.

Prompts describe only what the picture shows. The worker's Sana has no negative prompt, and
Homework 2 showed that image models follow "no ..." badly.

Usage, from the repository root:
    uv run python solutions/03-batch-media-generation-at-scale/homework3/orders.py
"""

from __future__ import annotations

import csv
import hashlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
SOURCE = REPO / "examples" / "mediafactory" / "data" / "kids.csv"
ORDERS = HERE / "orders.csv"
WORKER_CODE = REPO / "01-consistent-media-generation-on-serverless-gpus" / "code"

FIELDS: tuple[str, ...] = (
    "id",
    "name",
    "age",
    "wishlist",
    "wish",
    "greeting",
    "prompt",
    "gift",
    "scene",
)
MAX_PROMPT_CHARS = 600  # Sana's text encoder reads about 300 tokens
NEGATION = re.compile(r"\b(no|not|without|avoid|don't|never)\b", re.IGNORECASE)

# Wishlist items that don't read well as "playing with <item>", or that name a brand
GIFT_PHRASES = {
    "board games": "a board game",
    "books": "a stack of picture books",
    "camping gear": "a small camping lantern and backpack",
    "crafts": "a craft kit",
    "dance shoes": "a pair of dance shoes",
    "design software": "a laptop showing a colorful drawing program",
    "dinosaurs": "toy dinosaurs",
    "dolls": "a doll",
    "fabric": "bright rolls of sewing fabric",
    "filament": "a 3D printer with bright spools of filament",
    "fishing guide": "a fishing guidebook",
    "flying toys": "a toy glider",
    "gaming console": "a handheld game console",
    "headphones": "a pair of headphones",
    "horse toys": "toy horses",
    "ice skates": "a pair of ice skates",
    "lego set": "a set of building bricks",
    "musical instruments": "a toy xylophone and a little drum",
    "nature guide": "a nature guidebook",
    "patterns": "a sewing kit with paper patterns",
    "piano": "a toy piano",
    "planetarium": "a home planetarium projector",
    "puzzles": "a jigsaw puzzle",
    "rc helicopter": "a remote-control helicopter",
    "remote control car": "a remote-control car",
    "riding boots": "a pair of riding boots",
    "robots": "a toy robot",
    "roller skates": "a pair of roller skates",
    "science experiments": "a science experiment kit",
    "space toys": "a toy rocket",
    "speakers": "a small speaker",
    "sports equipment": "a bag of sports gear",
    "star chart": "a glowing star chart",
    "tech gadgets": "a small robot gadget",
    "tools": "a child's tool kit",
    "tracks": "a toy race-car track",
    "unicorns": "a plush unicorn",
    "video games": "a handheld game console",
    "binoculars": "a pair of binoculars",
}

# Berlin spots with little signage, so the judge's "no lettering" rule stays reachable
SCENES = (
    "on a snowy path in the Tiergarten park, with bare trees and old street lanterns",
    "on a bridge over the frozen Landwehr Canal, with houseboats along the bank",
    "on the wide open meadow of Tempelhofer Feld under a pale winter sky",
    "on a snowy meadow below the Victory Column, its golden angel shining above",
    "beside the river Spree on Museum Island, with a domed cathedral across the water",
    "in a cozy Kreuzberg courtyard strung with warm fairy lights",
    "on a snowy hill in Volkspark Friedrichshain, with sledge tracks behind",
    "on a rooftop terrace at dusk, the silver sphere of the TV Tower glowing in the distance",
)


def hero_gift(wishlist: str) -> str:
    """The first wishlist item, phrased as something a child can hold or play with."""
    first = wishlist.split(",")[0].strip()
    key = first.lower()
    if not key:
        raise ValueError("The wishlist is empty.")
    if key.startswith(("a ", "an ")):
        return key
    if key in GIFT_PHRASES:
        return GIFT_PHRASES[key]
    if key.endswith("s") and not key.endswith("ss"):
        return key  # plural: building blocks, comic books, beads
    return f"an {key}" if key[0] in "aeiou" else f"a {key}"


def who(age: int) -> str:
    """How the prompt and the brief name the child."""
    if age <= 3:
        return "toddler"
    if age <= 12:
        return f"{age}-year-old child"
    return f"{age}-year-old teenager"


def scene_for(order_id: str) -> str:
    """A stable Berlin spot for the order: the same ID always gets the same scene."""
    digest = hashlib.sha256(order_id.encode()).digest()
    return SCENES[digest[0] % len(SCENES)]


def without_article(gift: str) -> str:
    return re.sub(r"^(a|an) ", "", gift)


def build_order(row: dict[str, str]) -> dict[str, str]:
    """One worker row: the original columns plus wish, greeting, prompt, gift and scene."""
    age = int(row["age"])
    gift = hero_gift(row["wishlist"])
    scene = scene_for(row["id"])
    child = who(age)
    prompt = (
        "Whimsical children's storybook illustration in soft watercolor and ink. "
        f"A {child} happily playing with {gift} {scene}, on a snowy winter afternoon in Berlin. "
        "They are shown full body in the middle of the picture, smiling, with the gift "
        "clearly visible in their hands or right beside them. Warm golden light, gentle "
        "falling snow, rounded friendly shapes, cozy pastel colors."
    )
    return {
        "id": row["id"],
        "name": row["name"],
        "age": row["age"],
        "wishlist": row["wishlist"],
        "wish": (
            f"Dear {row['name']}, I heard you wished for {gift}. "
            f"Picture yourself with it {scene}. Have a wonderful winter!"
        ),
        "greeting": f"Happy holidays, {row['name']}! Enjoy your {without_article(gift)} in snowy Berlin.",
        "prompt": prompt,
        "gift": gift,
        "scene": scene,
    }


def judge_brief(order: dict[str, str]) -> str:
    """The Homework 3 brief, with the one gift the picture shows instead of the whole wishlist."""
    return (
        f"Storybook scene: {order['prompt']}\n"
        f"Must show: a {who(int(order['age']))} using this gift: {order['gift']}.\n"
        "Must not show: lettering or logos."
    )


def check_order(order: dict[str, str]) -> None:
    """Refuse a row the worker or Sana would handle badly."""
    if len(order["prompt"]) > MAX_PROMPT_CHARS:
        raise ValueError(f"{order['id']}: the prompt is longer than {MAX_PROMPT_CHARS} chars.")
    if found := NEGATION.search(order["prompt"]):
        raise ValueError(f"{order['id']}: the prompt says '{found.group()}'.")


def build_orders(source: Path = SOURCE) -> list[dict[str, str]]:
    with source.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    orders = [build_order(row) for row in rows]
    for order in orders:
        check_order(order)
    ids = [order["id"] for order in orders]
    if len(set(ids)) != len(ids):
        raise ValueError("Order IDs repeat.")
    return orders


def write_orders(orders: list[dict[str, str]], path: Path = ORDERS) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(orders)


def check_with_worker(path: Path = ORDERS) -> int:
    """Validate the CSV with the worker's own load_kids, as the homework asks."""
    sys.path.insert(0, str(WORKER_CODE))
    from batch_inference import load_kids  # noqa: PLC0415  # pyright: ignore[reportMissingImports]

    return len(load_kids(10_000, path))


def main() -> None:
    orders = build_orders()
    write_orders(orders)
    print(f"Wrote {len(orders)} orders to {ORDERS.relative_to(REPO)}")
    print(f"load_kids accepted {check_with_worker()} rows")


if __name__ == "__main__":
    main()

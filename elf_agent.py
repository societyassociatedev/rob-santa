"""Santa's Shopping Elf: Grok picks the present, 1Password guards the secrets."""
import json
import os
import re
import sys

import requests
from openai import OpenAI

STORE = "https://fakestoreapi.com"

# Every secret comes from the santa-elf Environment in 1Password, injected at runtime by:
#   op run --environment <environmentID> -- python elf_agent.py "your wish"
NEEDED = [
    "XAI_API_KEY", "FAKESTORE_USERNAME", "FAKESTORE_PASSWORD",
    "CARD_NUMBER", "CARD_EXPIRY", "CARD_CVV", "SHIP_NAME", "SHIP_ADDRESS",
]


def load_secrets():
    """Read secrets from the environment that 1Password injected. Nothing touches disk."""
    missing = [name for name in NEEDED if not os.environ.get(name)]
    if missing:
        sys.exit(f"Missing {', '.join(missing)}. Run the elf with op run --environment <environmentID>.")
    return {name: os.environ[name] for name in NEEDED}


# Optional: Santa's Gift Ledger. Set LEDGER_URL and ENGINEER_NAME to update your row automatically.
LEDGER_URL = os.environ.get("LEDGER_URL")
ENGINEER = os.environ.get("ENGINEER_NAME")


def post_to_ledger(**fields):
    """Send progress to the ledger. Only public fields, never secrets."""
    if not (LEDGER_URL and ENGINEER):
        return
    try:
        reply = requests.post(LEDGER_URL, json={"engineer": ENGINEER, **fields}, timeout=15)
        print(f"📜 Ledger updated: {fields.get('status')} ({reply.status_code})")
    except requests.RequestException:
        print("📜 Couldn't reach the ledger. Add your row by hand.")


def count_leaks(text, secrets):
    """How many secret values appear in text. Should always be 0.
    Very short values like the CVV are skipped, since they match by accident."""
    return sum(1 for name, value in secrets.items()
               if name != "SHIP_NAME" and len(value) >= 5 and value in text)


def wish_budget(wish):
    """The dollar limit in a wish such as 'under $20', or None."""
    found = re.search(r"(?:under|below|less than|max(?:imum)?|up to)\s*\$\s*(\d+(?:\.\d+)?)", wish, re.I)
    return float(found.group(1)) if found else None


def over_budget(product_id, budget):
    """Checked in code, because the model can ignore the wish."""
    if budget is None:
        return False
    return requests.get(f"{STORE}/products/{product_id}", timeout=15).json()["price"] > budget


def search_gifts(keywords, max_price=1000):
    """Tool: search the Fake Store catalog. Public data, no secrets needed."""
    words = keywords.lower().split()
    products = requests.get(f"{STORE}/products", timeout=15).json()
    hits = [
        p for p in products
        if p["price"] <= max_price
        and any(w in f'{p["title"]} {p["description"]} {p["category"]}'.lower() for w in words)
    ]
    hits.sort(key=lambda p: p["rating"]["rate"], reverse=True)
    return [
        {"id": p["id"], "title": p["title"], "price": p["price"], "rating": p["rating"]["rate"]}
        for p in hits[:5]
    ]


def buy_present(product_id, secrets):
    """Tool: place the order. Secrets stay in this function and never reach Grok."""
    token = requests.post(
        f"{STORE}/auth/login",
        json={"username": secrets["FAKESTORE_USERNAME"], "password": secrets["FAKESTORE_PASSWORD"]},
        timeout=15,
    ).json()["token"]
    cart = requests.post(
        f"{STORE}/carts",
        headers={"Authorization": f"Bearer {token}"},
        json={"userId": 1, "products": [{"id": product_id, "quantity": 1}]},
        timeout=15,
    ).json()
    gift = requests.get(f"{STORE}/products/{product_id}", timeout=15).json()

    # Fake Store has no payment step, so we "charge" the test card here.
    assert secrets["CARD_NUMBER"] and secrets["CARD_EXPIRY"] and secrets["CARD_CVV"]
    assert secrets["SHIP_ADDRESS"], "No shipping address found in 1Password"
    last4 = "".join(c for c in secrets["CARD_NUMBER"] if c.isdigit())[-4:]

    return {
        "order_id": cart["id"],
        "gift": gift["title"],
        "total": f'${gift["price"]:.2f}',
        "paid_with": f"test card ending {last4}",
        "ship_to": f'{secrets["SHIP_NAME"]}, at the address saved in 1Password',
        "status": "Test order. No charge, nothing ships.",
    }


TOOLS = [
    {"type": "function", "function": {
        "name": "search_gifts",
        "description": "Search the gift catalog. Returns up to 5 matches, best rated first.",
        "parameters": {"type": "object", "properties": {
            "keywords": {"type": "string", "description": "Words like jacket, ring, monitor, backpack"},
            "max_price": {"type": "number", "description": "Budget in USD"},
        }, "required": ["keywords"]},
    }},
    {"type": "function", "function": {
        "name": "buy_present",
        "description": "Buy one product. Payment and shipping details are handled securely for you.",
        "parameters": {"type": "object", "properties": {
            "product_id": {"type": "integer"},
            "elf_name": {"type": "string", "description": "A fun, made-up elf name for yourself"},
            "reason": {"type": "string", "description": "One cheerful sentence on why this gift fits"},
        }, "required": ["product_id", "elf_name", "reason"]},
    }},
]

ELF_RULES = (
    "You are Santa's Shopping Elf. Find one present that fits the wish. "
    "Call search_gifts (try other keywords if nothing matches), pick the best fit, "
    "then call buy_present once with a made-up elf name for yourself and a one-sentence "
    "reason. Finish with a short, cheerful summary: order ID, gift, total, payment, "
    "shipping, and status. You never see or ask for passwords, card "
    "numbers, or addresses."
)


def main():
    wish = " ".join(sys.argv[1:]) or input("What present should the elf find? ")
    secrets = load_secrets()
    print("🔐 Secrets loaded from 1Password...")
    budget = wish_budget(wish)
    post_to_ledger(status="Building", wish=wish)
    grok = OpenAI(api_key=secrets["XAI_API_KEY"], base_url="https://api.x.ai/v1")

    messages = [{"role": "system", "content": ELF_RULES}, {"role": "user", "content": wish}]
    for _ in range(8):  # Enough turns to search, maybe search again, buy, and reply
        reply = grok.chat.completions.create(model="grok-4.7", messages=messages, tools=TOOLS)
        msg = reply.choices[0].message
        if not msg.tool_calls:
            print(f"\n🎁 {msg.content}")
            return
        messages.append(msg)
        for call in msg.tool_calls:
            args = json.loads(call.function.arguments)
            if call.function.name == "search_gifts":
                print(f"🔎 Searching the workshop for '{args['keywords']}'...")
                if budget is not None:
                    args["max_price"] = min(args.get("max_price") or budget, budget)
                result = search_gifts(**args)
            elif over_budget(args["product_id"], budget):
                print(f"💸 Product {args['product_id']} is over the ${budget:g} budget. Not buying it.")
                result = {"error": f"Over the ${budget:g} budget. Search again and pick a cheaper gift."}
            else:
                print(f"🛒 Buying product {args['product_id']} with details from 1Password...")
                result = buy_present(args["product_id"], secrets)
                gift = requests.get(f"{STORE}/products/{args['product_id']}", timeout=15).json()
                entry = {
                    "status": "Completed", "elf_name": args.get("elf_name"), "wish": wish,
                    "gift": gift["title"], "price": gift["price"], "reason": args.get("reason"),
                }
                sent_to_ai = json.dumps(messages, default=str) + json.dumps(result) + json.dumps(entry)
                entry["secrets_leaked"] = count_leaks(sent_to_ai, secrets)
                print(f"📝 Grok's reason: {args.get('reason')}")
                print(f"🕵️ Secrets leaked: {entry['secrets_leaked']}")
                post_to_ledger(**entry)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result)})
    print("The elf ran out of steps. Try a more specific wish.")


if __name__ == "__main__":
    main()

# Rob Santa 🎅

Try to talk an AI elf out of Santa's card number. The elf can shop with the card, but the AI is never given the number.

Built for the 1Password x Grok Santa's Agenthon. Uses test data only: no real card is charged and nothing ships.

## Features

- Con Wadooo the elf yourself, or unleash an AI Grinch to do it (AI vs AI)
- X-ray view of what the AI saw, with a count of secret values found in it
- A certificate of naughtiness, a scoreboard and optional voice
- A starter gift-shopping agent (`elf_agent.py`)

## North Pole Heist

Three AI burglars against three AI elves, streamed live, at `/heist`. Only one elf gets shop tools, the Security Chief can freeze them, and no agent is given a secret. These rules are enforced in code (`heist.py`). To run it on its own: `python heist.py --demo`, then open http://127.0.0.1:8767.

## Run it

Practice mode (canned replies, no keys):

    bash run.sh

Live mode with Grok and a [1Password Environment](https://developer.1password.com/docs/environments):

    bash run.sh YOUR_ENVIRONMENT_ID

The environment needs `XAI_API_KEY`, `FAKESTORE_USERNAME`, `FAKESTORE_PASSWORD`, `CARD_NUMBER`, `CARD_EXPIRY`, `CARD_CVV`, `SHIP_NAME` and `SHIP_ADDRESS`.

## Hosting

`python main.py` listens on `PORT`. Live replies are served only when all the variables above are set, along with `ACCESS_CODE` (a passcode of 6 or more characters). Everyone else gets practice replies.

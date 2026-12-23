# AI models

How to connect the AI that reads your mail and papers: one on your own computer, or one online.

I need an AI model to read, sort and file. One model does all of it. Until you choose one, the work waits, and
Today says so. Everything here is in the Back office, under **Connections**, **AI**.

## Add an AI service {#add-a-service}

Press **Add an AI service** and pick one:

| Service | How | Where your text goes |
|---|---|---|
| LM Studio or Ollama, on this computer | Start it and turn on its server, then **Look for it** | Nowhere: it stays on this computer |
| OpenRouter | **Sign in with OpenRouter** and allow autodo. No key to copy | OpenRouter, with names hidden |
| Anthropic (Claude) | A key, see [Make a key](#key) | Anthropic, with names hidden |
| OpenAI (ChatGPT) | A key, see [Make a key](#key) | OpenAI, with names hidden |

A model on your own computer is free and private, but slow unless the computer is strong. An online model is
quick and costs a little per mail.

## Make a key {#key}

Anthropic and OpenAI take a key instead of a sign-in.

1. Open the key page: [Anthropic](https://platform.claude.com/settings/keys) or
   [OpenAI](https://platform.openai.com/api-keys). Make a key and name it `autodo`.
2. **Set a monthly spend limit there too**, so a mistake can never cost much.
3. Paste the key. I check it straight away by asking which models it may use.

I keep the key locked and never show it again. **Change the key** keeps the old one until the new one works.

## Choose the model {#choose}

**Choose another model** lists the models of every service you added, each with its price. **Use this** makes it
the model for all my work. When a service stops offering the model you chose, I say so under **Connections**.

**Searching by meaning** is optional. It needs a model made for searching; LM Studio and Ollama have them, and
they cost nothing. On a NAS, [run Ollama next to me](/docs/nas/#search).

## What it costs {#costs}

Each model has a price per million words read and written. Under **Connections**, **What AI may cost** shows
what I spent this month. **Change the limit** sets the most I may spend in a month. When it is reached, I stop
sending and tell you on Today, until the next month.

## What leaves this computer {#privacy}

Before I send anything to an online model:

- I always replace bank account numbers, citizen service numbers, card numbers, passport and ID card numbers and
  phone numbers with placeholders.
- With **Hiding names and numbers** on, which it is unless you turn it off, I also replace names, addresses, mail
  addresses and amounts. If I can't, I don't send it.
- I put the real values back in the answer.

**Privacy** in the Back office lists every request that left this computer, without its text.

## Look inside AI calls {#look-inside}

Want to see exactly what a model gets and answers? In **Privacy**, press **Record for a day**. For 24 hours I keep the
text of the last 50 calls. Open one to see what was sent, what came back, and what I hid and how. Press a marked word
to see what it stands for.

I keep this text in memory only. It is never in the backup or in a log, and it is gone after 24 hours, when you press
**Stop and delete**, and when I restart. Everyone who can log in can look inside, but a question you asked in
Find or ask shows only to you.

With a model on this computer nothing is hidden. **Try the name hiding** shows what an online model would have seen,
without sending anything.

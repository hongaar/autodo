# Banks

How to connect your bank, so I fetch your payments every night: most banks in Europe, Revolut
Business, and Trading 212.

I can only look. I can never pay, transfer, trade or change anything at your bank. A bank that is not in the list still
works with statement files.

## Connect a bank {#connect}

In the Back office, under **Connections**, **Connect a bank**. Find your bank in the list and press **Choose**.

- Most banks: you sign in at your bank, in a new tab, as you do in your bank app, and allow autodo to look for
  180 days. The first time, there is a [one-time setup](#setup) before that.
- **Revolut Business**: you paste a [read-only key](#revolut).
- **Trading 212**: you paste a [read-only key and its secret](#trading212).

Then you pick the area of each account, or **Leave out** for one I may not look at. I fetch the payments of the
last two years at once, and after that every night between 2 and 6 in the morning. **Fetch now** fetches at any
time.

An account you already give me statement files for stays one account: I keep each payment once.

## The one-time setup {#setup}

To reach your bank I go through Enable Banking, a licensed service that passes on what your bank shows and
nothing else. It is free for your own accounts. You set it up once:

1. Make a free account at [Enable Banking](https://enablebanking.com/cp/) and add an application. Choose
   **Production**, and give it the return address that autodo shows.
2. Download the public key in autodo and upload it there as the application's certificate. I make the key pair
   myself; its secret half stays locked in autodo.
3. Activate the application there by linking your accounts: every account I may look at, at each bank. Enable
   Banking passes on only the accounts you link.
4. Paste the application id that Enable Banking shows.

For a bank you add later, link its accounts at Enable Banking first, then connect it here. For a business account, Enable Banking's free use counts as a trial. It
works the same.

## No accounts came back {#no-accounts}

You chose accounts at your bank, but I say I got none. They are then most likely not linked to your application
yet: Enable Banking leaves out every account you did not link there. Open your application at
[Enable Banking](https://enablebanking.com/cp/), link the accounts, and connect the bank here again.

## Savings and investments {#savings}

I read savings accounts and pots your bank passes on, also when they have no IBAN. Many banks leave out savings
accounts, and none passes on investments. [Trading 212](#trading212) you can connect here. Add the others
yourself: in **Money**, open the list of accounts and press
**Add an account**. Tell me what it is worth and which payments go there. I then count it in, and treat those
payments as moves between your own accounts, not as spending.

Update the value whenever you like with **Update the value**. I never ask for it.

If I took a savings account for an everyday one, choose it in the same list and press **Change this account**.

## Revolut Business {#revolut}

1. In Revolut Business, open **Settings**, then **APIs**, then **API Console**, and make an API key named
   `autodo`. Tick only the read permissions: accounts and transactions.
2. Paste it in autodo. I check it straight away. It is kept locked, and I never show it.

## Trading 212 {#trading212}

For an Invest or Stocks ISA account. Trading 212 does not offer this for CFD accounts.

1. In the Trading 212 app, switch to your Invest account. Open **Settings**, then **API (Beta)**, and make a key
   named `autodo`. Tick only **account data**, **dividend history** and **transaction history**. Leave everything
   about orders off.
2. Trading 212 shows the key and its secret. Copy both at once: it shows the secret only this time.
3. Paste both in autodo. I check them straight away and say so when a permission is missing. They are kept
   locked, and I never show them.

Money then shows what the account is worth, cash included, what you put in, how much it is up, and its dividends.
Dividends and interest count as income. Money you move there from your own accounts counts as neither spending nor
income. I don't show each stock apart, and I can never buy, sell or take money out.

When you make a new key later, press **Change** in the row under Connections, then **Change the key**. Your
account and its area stay as they are.

## Renew every 180 days {#renew}

Your bank lets me look for 180 days at a time. Two weeks before that ends, I put a todo on Today. Press
**Renew**, sign in at your bank once more, and nothing else changes. When the permission has ended, I stop
fetching until you renew it.

## When a fetch does not add up {#off}

After each fetch I check that the payments add up to the balance your bank gives. When they don't, I still add
the payments. The account in Money then says how much the balance is off, and since when. That often settles by
itself, when a late payment comes in. After a week I ask what it is:

- **It's interest**: I count it as income, and do the same with what fits interest from then on.
- **Use the bank's balance**: I start again from your bank's balance, and the difference is gone.

Missing a payment? Give me a bank statement, and I add what isn't there yet.

## Interest without a payment {#interest}

Some banks, such as Wise, can add interest to your balance without a payment. I work that interest out from the
balance: what is left once the payments are taken off, as long as it is small enough to be interest. The first
time, I ask you once on Today whether it is interest. After a yes I count it by myself, as one line a month under
Income. Open that line to see how I worked it out. After a no I don't ask again for that account.

Changed your mind? Pick the account in Money, press **Change this account**, and choose how interest comes in.

## Remove a bank {#remove}

**Remove** in the bank's row ends the permission at the bank. The payments I fetched stay in Money.

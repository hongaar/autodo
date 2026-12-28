# Banks

How to connect your bank, so I fetch your payments every night: most banks in Europe, and Revolut Business.

I can only look. I can never pay, transfer or change anything at your bank. A bank that is not in the list still
works with statement files.

## Connect a bank {#connect}

In the Back office, under **Connections**, **Connect a bank**. Find your bank in the list and press **Choose**.

- Most banks: you sign in at your bank, in a new tab, as you do in your bank app, and allow autodo to look for
  180 days. The first time, there is a [one-time setup](#setup) before that.
- **Revolut Business**: you paste a [read-only key](#revolut).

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
accounts, and none passes on investments. Add those yourself: in **Money**, open the list of accounts and press
**Add an account**. Tell me what it is worth and which payments go there. I then count it in, and treat those
payments as moves between your own accounts, not as spending.

Update the value whenever you like with **Update the value**. I never ask for it.

If I took a savings account for an everyday one, choose it in the same list and press **Change this account**.

## Revolut Business {#revolut}

1. In Revolut Business, open **Settings**, then **APIs**, then **API Console**, and make an API key named
   `autodo`. Tick only the read permissions: accounts and transactions.
2. Paste it in autodo. I check it straight away. It is kept locked, and I never show it.

## Renew every 180 days {#renew}

Your bank lets me look for 180 days at a time. Two weeks before that ends, I put a todo on Today. Press
**Renew**, sign in at your bank once more, and nothing else changes. When the permission has ended, I stop
fetching until you renew it.

## When a fetch does not add up {#off}

After each fetch I check that the payments add up to the balance your bank gives. When they don't, I add
nothing, the bank's row says how much it was off, and I try again the next night.

## Remove a bank {#remove}

**Remove** in the bank's row ends the permission at the bank. The payments I fetched stay in Money.

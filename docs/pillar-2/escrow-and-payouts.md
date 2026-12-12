# Held funds, payouts and earned media value

> [2026-12-12 11:25] [@david] Research snapshot. Prices checked December 12, 2026. Not legal or tax advice. [P2 requirements](../pillar-2-verification-escrow.md) · [Implementation research](implementation-research.md) · [Status](STATUS.md)

The hackathon simulates the ledger. Afterwards, **a licensed payment provider must hold the brand's money. HYPEUP should never hold it in its own bank account.** Stripe Connect's separate charges and transfers fit the flow: the brand pays once per campaign and each verified video triggers one transfer.

## Naming: avoid "escrow"

Stripe states that escrow has a precise legal definition and that it does not provide escrow services. In the product and pitch, prefer **"held funds" or "pay on verification"**. [Stripe manual payouts](https://docs.stripe.com/connect/manual-payouts)

Under PSD2, a marketplace that collects money owed to sellers is generally doing regulated payment activity. The commercial agent exclusion covers a platform acting for only one side, and HYPEUP acts for brand and influencer. Keep the money in the provider's regulated accounts. [Stripe PSD2 guide](https://stripe.com/en-cz/guides/how-psd2-impacts-marketplaces-and-platforms) · [Adyen on PSD3/PSR](https://www.adyen.com/en_GB/knowledge-hub/psd3)

## Stripe Connect

| Topic | Finding | Source |
| --- | --- | --- |
| Fund flow | Brand pays a charge tagged `transfer_group=campaign_X`. Each verified video creates a Transfer to the influencer's connected account. One charge can fund many transfers. Romania is supported. | [Separate charges and transfers](https://docs.stripe.com/connect/separate-charges-and-transfers) |
| Commission | Transfer less than was charged; the remainder stays with the platform. `application_fee_amount` does not apply to this flow. | Same |
| Settlement | Set `source_transaction` so a transfer waits for the brand's funds. Refunds do not reverse transfers automatically. | Same |
| How long funds can wait | Manual payouts must go out within **90 days** in Romania. Hold funds only for a clear purpose with a commitment to transfer, which matches pay-on-verification. | [Manual payouts](https://docs.stripe.com/connect/manual-payouts) · [Account balances](https://docs.stripe.com/connect/account-balances) |
| Payouts in Romania | New accounts: 7 calendar days, later 3 business days. Minimum 5 RON. | [Payouts](https://docs.stripe.com/payouts) |
| Account types | Express (Stripe-hosted onboarding and dashboard) and Custom are available in Romania; Stripe now recommends Accounts v2 for new platforms. | [Connect accounts](https://docs.stripe.com/connect/accounts) |

| Fee | Price | Source |
| --- | --- | --- |
| Active connected account (paid out that month) | 10 lei/month | [Connect pricing](https://stripe.com/connect/pricing) |
| Each payout | 0.25% + 1.50 lei | Same |
| Card payment, standard EEA card | 1.5% + 1.00 RON | [Stripe Romania pricing](https://stripe.com/en-ro/pricing) |

**Unverified:** whether a Romanian private individual (not a PFA, a sole trader) can onboard, and whether payouts can be in EUR. Check both in Stripe test-mode onboarding.

## Alternatives

| Provider | Price | Note |
| --- | --- | --- |
| Mangopay | Quote only on the official page | EU-licensed e-wallets with a fees wallet. [Pricing](https://mangopay.com/pricing) · [Fees](https://docs.mangopay.com/guides/fees) |
| Adyen for Platforms | $0.13 per transaction + Interchange++ + 0.60% for Visa/Mastercard | Platform and payout fees by quote. [Pricing](https://www.adyen.com/pricing) |
| PayPal Payouts | Around 2% per payout, capped | EEA marketplace rates by quote. [Fees](https://developer.paypal.com/docs/payouts/standard/reference/fees) |
| Revolut Business | Plan-based transfer allowances | A bank account, not a marketplace licence, so it does not solve holding brand money. |

## Romanian tax notes (unverified, not advice)

- Influencers paid as a PFA on real income pay 10% income tax, 10% health contribution (CASS, capped) and 25% pension contribution (CAS) above 12 minimum salaries. ANAF published social-media income guidance in July 2026 that this research could not read. [Overview](https://contabilul.manager.ro/a/30013/ce-obligatii-fiscale-ai-ca-pfaiiif-ghid-complet-pentru-venituri-si-taxe-in-2026.html) · [ANAF coverage](https://www.capital.ro/primesti-bani-din-facebook-instagram-sau-tiktok-anaf-explica-ce-obligatii-fiscale-ai.html)
- HYPEUP's commission invoices to brands are B2B and go through RO e-Factura within 5 working days. [EU eInvoicing: Romania](https://ec.europa.eu/digital-building-blocks/sites/spaces/DIGITAL/pages/467108898/eInvoicing+in+Romania)

## Earned media value

There is no standard formula, and engagement on top of an ad CPM can double-count. One published calculator uses:

`EMV = views / 1000 × CPM + likes × $0.10 + comments × $1.00`, with CPM $6 for TikTok and $9 for Instagram. [EMV calculator](https://www.shortsintel.com/tools/emv-calculator) · [Caveats](https://viral.app/blog/guides/earned-media-value-calculator)

Use one formula for every campaign, show it next to the number, and compare only within HYPEUP.

## Hackathon implementation

Keep a ledger in `apps/api`: `FUND` when the campaign is created, `RELEASE` and `COMMISSION` when a submission is verified, `REFUND` for budget left at campaign end. `escrowRemainingEur` is the sum. A later Stripe integration maps `FUND` to the charge and `RELEASE` to a transfer.

# Pillar I status

Updated December 12, 2026. Scope: [event clipping requirements](../pillar-1-event-clipping.md).

| Work | State | Evidence or next action |
| --- | --- | --- |
| Requirements | Documented | Two selection modes, eight signals, editing and live support are in the requirements. |
| Local baseline | Smoke-tested | A synthetic 48-second MP4 had a louder tone at 20–30 s. The local worker ranked 19.5–31.5 s first. All three exports measured 12 s. Four focused tests passed for window selection and logo matching. |
| Implementation and cost research | In progress | Compared the local worker, selective paid video analysis, managed video search and managed clipping. Preparing cost assumptions and additional research leads. |
| Evaluation on concert footage | Next | Label interesting moments and sponsor appearances independently. Include quiet interactions, camera cuts, logos near frame edges and intervals with no sponsor. |
| Product decisions | Open | Define audio proximity, rules for mixing footage and the acceptable delay for live suggestions. |

The worker and tests above exist in the local HypeUp prototype. The shared repository currently contains documentation. Real-event accuracy and end-to-end live latency still need measurement.

## Activity log

- **2026-12-12** — Reviewed P1, inspected the local media worker, tested the baseline on generated media and checked provider documentation. Paid API spend for this research was $0.

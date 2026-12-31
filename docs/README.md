# Where to start

**What holds now**

| | |
|---|---|
| [ENGINE](ENGINE.md) | the evidence engine: what it reads, what it refuses, and what was measured |
| [ARCHITECTURE](ARCHITECTURE.md) | the engine's layers, and which parts are deliberately not agents |
| [DATA_CONTRACT](DATA_CONTRACT.md) · [FIELD_PROVENANCE](FIELD_PROVENANCE.md) | what a corpus may hold, and where each field comes from |
| [DESIGN_SYSTEM](DESIGN_SYSTEM.md) | what every page is drawn with |
| [SELLER_LISTINGS](SELLER_LISTINGS.md) | ads sellers post here themselves: built, and off until an SMS account exists |
| [webapp/README](../webapp/README.md) | the engine's settings |

**How it got here**

| | |
|---|---|
| [DECISIONS](DECISIONS.md) | Caro's design record, D1 to D148 |
| [market/DECISIONS](market/DECISIONS.md) · [market/HANDOFF](market/HANDOFF.md) · [market/README](market/README.md) | KhodroBin's |
| everything else here | plans, runs and measurements, each with its date |

These records were written about CARO and KhodroBin before they became Nurbala. The
name was changed in them so that a search finds one project; the dates, numbers and
addresses were not. Where one names a server at Hetzner, a worker on the owner's
machine, Vercel or Grafana, that part was left out of the merge: the live stack
([docker-compose.prod.yml](../docker-compose.prod.yml)) already did its job.

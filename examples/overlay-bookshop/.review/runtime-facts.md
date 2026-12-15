# Runtime facts (invented example)

- Servers run in UTC. Shops are in several zones; a "day" is the shop's day.
- Two web replicas and one worker. In-memory locks do not work across them.
- Release order: API, then worker, then web. The till app is updated by hand, and old versions stay in use for about six months.

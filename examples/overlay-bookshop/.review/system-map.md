# System map (invented example)

| Model | Sinks | What breaks if you forget one |
|---|---|---|
| Book | search index, public catalogue page | a renamed book cannot be found |
| Order | analytics table, receipt email, till app | revenue report disagrees with the till |
| Stock | shelf screen, reorder job | a sold-out book is reordered twice, or never |

| Limit | Value | Source |
|---|---|---|
| Queue message | 256 KB | queue settings |
| Search bulk request | 5 MB | search cluster settings |

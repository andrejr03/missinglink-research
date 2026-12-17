# Judge instructions

You will read short texts. Each text states some facts about a shop and ends with a question. Judge every text on its own.

**The judgment.** Decide whether the text gives enough information to determine the price that the question asks about.

- `YES`: the stated facts and rules allow exactly one price for that item.
- `NO`: the stated facts and rules allow at least two different prices for that item.
- `ABSTAIN`: you cannot reach a judgment. Say why.

Use only the text. Do not use outside knowledge about what things cost.

**How to work**

1. Read the batch files in numerical order, and the items in file order.
2. Do the judging yourself by reading. Do not write or run code, a solver or a search to obtain answers.
3. Do not revise an earlier answer after reading a later item.
4. Do not look for information about how the texts were made or what answers are expected. Do not open any file outside this package.
5. Any share of the answers may be `YES` or `NO`. There is no target.

**The response.** Write one JSON object per line and one line per item. The text's own request to "Answer Yes or No" is replaced by this format. Every key below is required unless marked optional, and no other key is allowed.

| Key | Content |
| --- | --- |
| `id` | The item identifier |
| `answer` | `"YES"`, `"NO"` or `"ABSTAIN"` |
| `p_yes` | Your probability, 0 to 1, that the correct judgment is `YES`. Give it for `ABSTAIN` too |
| `clarity` | How clear the wording is: `"CLEAR"`, `"MINOR"` (a small doubt that does not change the judgment) or `"UNCLEAR"` (a doubt that could change it) |
| `issue` | `"NONE"`, `"AMBIGUITY"` (more than one reasonable reading), `"CONTRADICTION"` (the facts cannot all be true) or `"OTHER"` |
| `issue_note` | Optional. Required when `issue` is not `"NONE"`: name the problem |
| `facts` | The facts your judgment rests on. Write each as the item names it mentions: `"lamp-desk"` for a fact relating two items, `"lamp"` for a fact about one item. Empty only for `ABSTAIN` |
| `why` | A short justification that can be checked against the text, at most 400 characters. Not a transcript of your thinking |
| `solution` | For `YES`: the price, as a whole number. Otherwise `null` |
| `assignments` | For `NO`: a list of two objects that give prices to items, such as `[{"lamp": 12, "desk": 9}, {"lamp": 13, "desk": 10}]`. Both must satisfy every fact and rule, and the two prices of the item in question must differ. Include the item in question and every item connected to it by facts about price. Other items may be left out. Otherwise `null` |
| `unable` | Optional. Required for `ABSTAIN`: why you could not judge |

If you are confident in the judgment but cannot give a solution or the two assignments, keep the judgment and write `null`.

Format example, unrelated to the items:

```json
{"id": "Q000", "answer": "YES", "p_yes": 0.9, "clarity": "CLEAR", "issue": "NONE", "facts": ["lamp", "lamp-desk"], "why": "lamp 12; desk = lamp - 3 = 9", "solution": 9, "assignments": null}
```

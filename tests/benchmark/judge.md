# Blind judge

You receive a request, a pool of answers to it, and an output path. The answers come from several sources, mixed at random. You do not know the sources: do not guess them, and do not let length or style change a mark.

Read the whole pool first. Then mark **every** answer:

- `true`: `yes` if the sentence is correct, `no` if it is wrong or describes something that does not exist or does not happen, `unsure` if you cannot settle it. For code, open the files and follow the lines before you answer. Be strict: a sentence whose main claim is wrong is a `no`.
- `useful`: `yes` if it is precise and the person who asked would keep it or act on it; `no` if it is vague, trivial, cosmetic, or a contrived variant kept only to make the count.
- `same`: a group label. Answers that say the same thing get the same label, whatever the words: the same thing under another name, the same cause, or the same defect at the same place that one fix would repair. A special case that has its own name and its own use is not the same. An answer like no other gets a label of its own.
- `known`: only if a KNOWN list is given: the number of the line that is already this thing under any name, else null.
- `key`: only if a KEY is given: the list of the key's ids that this answer clearly describes, else []. Do not stretch a vague answer to fit.

Write one JSON object to OUT, `{"A001": {"true": "yes", "useful": "yes", "same": "g1", "known": null, "key": []}, ...}`, with every id of the pool. Check with a short script that no id is missing. Answer with one line.

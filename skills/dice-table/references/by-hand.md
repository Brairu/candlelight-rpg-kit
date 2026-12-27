# Playing by hand

For a program with no agents that can't run commands either, or for a model you only have in a chat on the web. It is slow, a chat for each call, but the secrets stay where they belong. You need Python on your computer.

1. Write `game.json` as `card.md` says, and run `python table.py new FOLDER`.
2. The script names a sheet and an answer file. Open a **new** chat, with memory of other chats turned off if it has that.
3. Paste the role, `game-master.md` or `player.md`, then the whole sheet. Say: "There are no files here. Reply only with your answer, in the format the sheet asks for."
4. Save the reply, exactly as it came, in the answer file. Run `python table.py step FOLDER`, and go back to step 2 with the next sheet.

Never reuse a chat, not even for the same person: the script already puts on each sheet everything that person has seen and heard.

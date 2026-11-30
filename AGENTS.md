Everything an agent (or a person) needs to work on this code is in [CLAUDE.md](CLAUDE.md):
how the owner wants work done, how to run and test the game, how the code fits together, and
where things stand. The design is in [ENTWINED_DESIGN.md](ENTWINED_DESIGN.md).

The rules that matter most, in short (CLAUDE.md has the detail):

- Design, story and balance decisions are the owner's: lay out options with a recommendation and
  wait. Bug fixes, polish and direct requests: just do them.
- Commit and push only when the owner says so. Commit messages end with a `Co-Authored-By:` line
  for the AI model that did the work.
- Never put spoilers (pictures or clips of the ending) in the repository.
- Send pictures of anything visual; the owner often checks from a phone.
- Python standard library only. After a change, run the quick taste for every hero (see CLAUDE.md,
  "Running and testing"); GitHub runs the checks again on every push.

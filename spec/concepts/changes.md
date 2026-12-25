# Changes

A change is one step in what a [project](projects.md) is, from what you want to code that does
it. The first one is what [initializes](../features/initialize.md) the project, and every
[improvement](../features/improve.md) is another.

## What it has

Each change is a folder in `changes` of the project, with a number and a name, such as
`0002.due-dates`. In there is:

- What you said you want, in your words.
- A **PRD**: why, and what changes in the spec and the legal aspects.
- A **design**, if the change is about how things look, with what changes there.
- An **ADR**, if it is about the stack, with what changes there and why.

They have the text that goes into the spec, design, stack and legal of the project.

## How it goes

1. **Say what you want.**
2. **The agent works it out**, and writes the documents. It cannot change anything else yet, or
   run anything. This is enforced.
3. **You approve them.** You see one document after the other, and approve it or say what
   should be different. Then the agent writes it again, for as long as it takes.
4. **The agent builds it.** It has all documents and what you said to go by. It brings the spec,
   design, stack and legal up to date, and has the code do the same.

- Nothing of the project changes before you approved all of it. If a document changes after you
  approved it, you have to approve it again.
- It is a draft, approved or done. You can stop at any time, and go on with it another day. You
  can also edit a draft yourself, or drop it by deleting its folder.
- A change that is approved, but not all built, goes on with the building.
- What is done stays as it was approved. The spec, design, stack and legal say what is true now,
  and the changes how it got there.
- It needs somebody at the terminal. Nothing gets built that nobody approved.
- Each time the agent is put to work is a [run](runs.md). All of them share one budget, for as
  long as you don't stop in between.

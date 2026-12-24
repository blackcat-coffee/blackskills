# Documentation for people

The spec and `SKILL.md` serve maintainers and agents. These pages serve a person who wants to use the skill, and will later be turned into HTML.

## Where

The documentation folder the repo already uses for its users, otherwise `docs/skills/`. Link its front page from the repo's README. It stays outside the skill folder, so it is not installed.

## Pages

A **topic** is one skill, or closely related skills together. Its title and folder name the skills themselves, such as "Wrap and resume", so a reader never looks for a command that does not exist.

```text
docs/skills/
├── README.md        front page: what this is and who it is for, then the topics in reading order
└── <topic>/
    ├── README.md    one-line summary, link to the how-to, the idea with a Mermaid diagram,
    │                when to use it, common mistakes
    ├── how-to.md    numbered steps: what you type, what you get back
    └── reference.md only where there are settings: setting, what it does, values, default
```

## Writing

- From high level to detail: a page says the short version and links to the rest.
- One question per page. A paragraph has at most three sentences; a list or table replaces a longer one.
- Plain words, written to the reader. A term is explained where it first appears.
- A how-to shows only exchanges that were really run, shortened. Leave out what was not run.
- Related links sit in the text.
- Plain Markdown and Mermaid, with relative links.

## Navigation

Write no navigation by hand. After the pages, run:

```sh
python3 <this skill's folder>/scripts/docs.py <documentation folder>
```

It puts the same block at the top and bottom of every page: previous and next, then the way up. The order comes from the links: the front page links each topic's `README.md`, and that links the topic's other pages. With `--check` it changes nothing and fails on a broken link, an unlinked page or old navigation.

A folder that already has documentation of another shape keeps it: follow that, and leave the script out.

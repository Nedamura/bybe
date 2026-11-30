# Bybe frontend

Bybe's pages are Flask templates (`bybe/templates/`) with shared styles (`bybe/static/css/bybe.css`)
and one TypeScript file per page in `frontend/src/` (DEC-032, DEC-033). There is no framework and
no bundler: the TypeScript compiler (`tsc`) turns each `.ts` file into a `.js` file in
`bybe/static/js/`, and the browser loads it as an ES module.

## Setup (once per computer)

1. Install Node.js (the LTS version) from nodejs.org. Check it in a new terminal:
   `node -v` and `npm -v`.
2. In the project folder, install the TypeScript compiler (listed in `package.json`):

   ```
   npm install
   ```

## Every time you work on Bybe

Run these in two terminals:

```
flask run           # the backend and the pages, on http://127.0.0.1:5001
npm run watch       # recompiles the TypeScript whenever a .ts file is saved
```

Or build once with `npm run build`. The compiled `.js` files are not committed to Git, so run a
build after pulling. If you forget, every page shows a notice saying the scripts haven't been
built.

## Files

| File | What it does |
|---|---|
| `src/api.ts` | `request()` and the `get` / `post` / `patch` / `del` shortcuts: every call to the JSON API goes through here, and every reply is an `ApiResult` that must be checked (`if (!result.ok) …`) before its data can be used |
| `src/types.ts` | The shapes of the API's replies, copied from the Flask routes. Update them when a route changes |
| `src/<page>.ts` | The code for one page, for example `home.ts` for `templates/home.html` |

## Rules the compiler enforces (`tsconfig.json`)

- **Imports end in `.js`**, even in `.ts` files (`import { get } from "./api.js";`). The browser
  loads the compiled `.js` files, so that is the name it needs.
- **Strict mode:** a value that may be missing (`null`) must be checked before it is used.
- **No output on errors:** if there is a type error, no JavaScript is written, so the page keeps
  its last working version and the terminal shows the error.

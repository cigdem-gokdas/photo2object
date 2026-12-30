# Contributing to photo2object

Trying it and writing down what went wrong is as useful as code.

## Where help is wanted

- [Measure a real object and compare](https://github.com/cigdem-gokdas/photo2object/issues/1) · a good first one
- [Take light and shadow out of the colours](https://github.com/cigdem-gokdas/photo2object/issues/2)

The current list: [help wanted](https://github.com/cigdem-gokdas/photo2object/issues?q=is%3Aopen+label%3A%22help+wanted%22). Something else is welcome too; for a big change open an issue first.

## Set up and test

```bash
uv sync                     # no model weights
uv run ruff check .
uv run pytest -q
```

The same checks run on every pull request.

## Please keep to this

- No photos of people, and only photos you took yourself or may share.
- No model weights in the repository.
- A size is never invented: the tool must say where a number comes from.
- Small pull requests, one thing each. Say what you tried and what you saw.
- Written with AI? Fine, if you ran it and can explain it.

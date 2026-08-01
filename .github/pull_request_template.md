# Pull Request

> [!NOTE]
> We use [Conventional Commits](https://www.conventionalcommits.org/) for commit messages.

## Description

Please include a summary of the changes and the issue being addressed.

Fixes # (issue number)

## Type of Change

- [ ] 🐛 Bug fix (non-breaking change that fixes an issue)
- [ ] ✨ New feature (non-breaking change that adds functionality)
- [ ] 💥 Breaking change (fix or feature that would cause existing functionality to not work as expected)
- [ ] 📚 Documentation update
- [ ] 🎨 UI/Style changes
- [ ] ♻️ Refactoring (no functional changes)
- [ ] 🚀 Performance improvements
- [ ] 🔒 Security enhancement
- [ ] 🧪 Test additions or improvements
- [ ] ⚙️ CI/CD pipeline changes
- [ ] 🏗️ Build/system/tooling changes

## Testing

- [ ] All existing tests pass (`cd backend && python -m pytest tests/` and `cd frontend && npx vitest run`)
- [ ] New tests added for new functionality
- [ ] Manual testing completed in local environment
- [ ] TypeScript compiles without errors (`cd frontend && npx tsc --noEmit`)
- [ ] Linter passes (`cd frontend && npx next lint`)
- [ ] Backend lint passes (`cd backend && ruff check app`)
- [ ] Production build succeeds (`cd frontend && npm run build`)

## Screenshots (UI changes)

If the change affects the UI, please include before/after screenshots.

## Checklist

- [ ] My code follows the project's style guidelines (`ruff format` for Python, `prettier` for JS/TS)
- [ ] I have performed a self-review of my code
- [ ] I have commented my code, particularly in hard-to-understand areas
- [ ] I have made corresponding changes to the documentation
- [ ] My changes generate no new warnings
- [ ] I have added tests that prove my fix is effective or my feature works
- [ ] New and existing unit tests pass locally with my changes

## Additional Notes

Any additional context, concerns, or questions for reviewers.

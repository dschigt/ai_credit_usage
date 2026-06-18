# Git Workflow

Before changes:

```bash
git status
git branch
git checkout main
git pull
git checkout -b feature/<short-feature-name>
```

During work:

```bash
git status
git diff
python3 -m pytest
```

Finalize work:

```bash
git add .
git commit -m "Clear description of change"
```

Merge and restart only after explicit approval:

```bash
git checkout main
git merge feature/<short-feature-name>
sudo systemctl restart ai_credit_usage
```


from __future__ import annotations

# large directories become hard to navigate so direct ownership stays intentionally bounded
KMaxDirectFiles = 32

# ascii stems keep imports predictable across every operating system and review tool
KStemPattern = r"^[A-Z][A-Za-z]*$"

# owned code trees require directory validation without changing external research path identities
KCodeRoots = frozenset({"src", "tools", "typings", "tests"})

# fixed ecosystem identities stay explicit so ordinary nested files cannot borrow exemptions
KToolPathSet = frozenset(
    {
        ".gitattributes",
        "cubic.yaml",
        ".agents/skills/standard-pr-practice/agents/openai.yaml",
        ".github/CODE_OF_CONDUCT.md",
        ".github/CodeQL/extensions/KitPython/codeql-pack.yml",
        ".github/ISSUE_TEMPLATE/config.yml",
        ".github/PULL_REQUEST_TEMPLATE.md",
        ".github/dependabot.yml",
        ".gitignore",
        ".gitleaksignore",
        ".greptile/config.json",
        ".hoplite/settings.json",
        ".kiro/settings/mcp.json",
        "Cli/KitCli/__main__.py",
        "pyproject.toml",
        "src/convert/__main__.py",
        "uv.lock",
        "tools/ReviewCloudflare/package.json",
        "tools/ReviewCloudflare/package-lock.json",
        "tools/ReviewCloudflare/pyproject.toml",
        "tools/ReviewCloudflare/uv.lock",
        "typings/defusedxml/__init__.pyi",
        "typings/js/__init__.pyi",
        "typings/pyodide/__init__.pyi",
        "typings/pyodide/ffi.pyi",
        "typings/workers/__init__.pyi",
    }
)

# pytest discovery and python packages require these exact lowercase standard names
KStandardNames = frozenset({"__init__.py", "conftest.py"})

# native libraries keep vendor identity names because loaders resolve those names externally
KBinarySuffixes = frozenset({".dll"})

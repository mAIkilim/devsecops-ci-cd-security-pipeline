"""Generate intentionally vulnerable, synthetic controls in a disposable CI checkout."""

import argparse
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", choices=["clean", "secret", "sql", "dependency", "container", "dast"])
    scenario = parser.parse_args().scenario

    if scenario == "secret":
        token = "DEVSECOPS_LAB_" + "A1" * 12
        Path("app/lab_control.py").write_text(f"DEMO_TOKEN = {token!r}\n", encoding="utf-8")
    elif scenario == "sql":
        source = 'def unsafe_lookup(cursor, name):\n    return cursor.execute(f"SELECT * FROM items WHERE name = \'{name}\'")\n'
        Path("app/lab_control.py").write_text(source, encoding="utf-8")
    elif scenario == "dependency":
        with Path("requirements.txt").open("a", encoding="utf-8") as requirements:
            requirements.write("\nrequests==2.19.1\n")
    elif scenario == "container":
        dockerfile = Path("Dockerfile")
        source = dockerfile.read_text(encoding="utf-8")
        dockerfile.write_text(
            source.replace("USER 10001", "RUN pip install --no-cache-dir --no-deps requests==2.19.1\nUSER 10001"),
            encoding="utf-8",
        )
    elif scenario == "dast":
        application = Path("app/main.py")
        source = application.read_text(encoding="utf-8")
        application.write_text(
            source.replace('    response.headers["X-Content-Type-Options"] = "nosniff"\n', ""),
            encoding="utf-8",
        )

    print(f"Scenario: {scenario}")


if __name__ == "__main__":
    main()

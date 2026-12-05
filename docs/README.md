# Papilio documentation

## Install Papilio

From the repository checkout, create and activate a virtual environment using
Python 3.13 or later. These commands use sh or Bash.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install .
```

## Check your installation

Run this command from outside the checkout to confirm Python can import the
installed package.

```sh
python -I -c "from importlib.metadata import version; import papilio.db; print(version('papilio'))"
```

The development checkout prints `6.0.0.dev1`. This version provides the base
package and the `papilio.db` namespace. If Python can't find the package, check
that you activated the same environment you installed it in.

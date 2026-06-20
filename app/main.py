import sys
import os
import shlex
import subprocess


def find_executable(command):
    for directory in os.environ.get("PATH", "").split(os.pathsep):
        path = os.path.join(directory, command)

        if os.path.isfile(path) and os.access(path, os.X_OK):
            return path

    return None


def main():
    builtins = ["echo", "exit", "type", "pwd", "cd"]

    while True:
        sys.stdout.write("$ ")
        sys.stdout.flush()

        try:
            command = input()
        except EOFError:
            break

        try:
            parts = shlex.split(command, posix=True)
        except ValueError:
            continue

        if not parts:
            continue

        redirect_file = None

        if ">" in parts:
            idx = parts.index(">")
            redirect_file = parts[idx + 1]
            parts = parts[:idx]

        elif "1>" in parts:
            idx = parts.index("1>")
            redirect_file = parts[idx + 1]
            parts = parts[:idx]

        if not parts:
            continue

        if parts[0] == "exit" and (
            len(parts) == 1 or (len(parts) == 2 and parts[1] == "0")
        ):
            break

        output = None

        if redirect_file:
            output = open(redirect_file, "w")

        if parts[0] == "echo":
            text = " ".join(parts[1:])

            if output:
                print(text, file=output)
            else:
                print(text)

        elif parts[0] == "pwd":
            text = os.getcwd()

            if output:
                print(text, file=output)
            else:
                print(text)

        elif parts[0] == "cd":
            if len(parts) > 1:
                directory = parts[1]

                if directory == "~":
                    directory = os.environ.get("HOME", "")

                if os.path.isdir(directory):
                    os.chdir(directory)
                else:
                    print(f"cd: {parts[1]}: No such file or directory")

        elif parts[0] == "type":
            if len(parts) > 1:
                target = parts[1]

                if target in builtins:
                    text = f"{target} is a shell builtin"
                else:
                    path = find_executable(target)

                    if path:
                        text = f"{target} is {path}"
                    else:
                        text = f"{target}: not found"

                if output:
                    print(text, file=output)
                else:
                    print(text)

        else:
            path = find_executable(parts[0])

            if path:
                subprocess.run(
                    parts,
                    executable=path,
                    stdout=output
                )
            else:
                message = f"{parts[0]}: command not found"

                if output:
                    print(message, file=output)
                else:
                    print(message)

        if output:
            output.close()


if __name__ == "__main__":
    main()
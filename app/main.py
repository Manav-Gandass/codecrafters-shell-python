import sys
import os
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

        command = input()

        if command == "exit" or command == "exit 0":
            break

        parts = command.split()

        if not parts:
            continue

        if parts[0] == "echo":
            print(" ".join(parts[1:]))

        elif parts[0] == "pwd":
            print(os.getcwd())

        elif parts[0] == "cd":
            if len(parts) > 1:
                directory = parts[1]

                if directory == "~":
                    directory = os.path.expanduser("~")

                if os.path.isdir(directory):
                    os.chdir(directory)
                else:
                    print(f"cd: {parts[1]}: No such file or directory")

        elif parts[0] == "type":
            target = parts[1]

            if target in builtins:
                print(f"{target} is a shell builtin")
            else:
                path = find_executable(target)

                if path:
                    print(f"{target} is {path}")
                else:
                    print(f"{target}: not found")

        else:
            path = find_executable(parts[0])

            if path:
                subprocess.run(parts, executable=path)
            else:
                print(f"{command}: command not found")


if __name__ == "__main__":
    main()
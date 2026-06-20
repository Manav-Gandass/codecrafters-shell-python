import sys


def main():
    builtins = ["echo", "exit", "type"]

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

        elif parts[0] == "type":
            if len(parts) > 1 and parts[1] in builtins:
                print(f"{parts[1]} is a shell builtin")
            elif len(parts) > 1:
                print(f"{parts[1]}: not found")

        else:
            print(f"{command}: command not found")


if __name__ == "__main__":
    main()
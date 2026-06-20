import sys


def main():
    while True:
        sys.stdout.write("$ ")
        sys.stdout.flush()

        command = input()

        if command == "exit 0":
            break

        parts = command.split()

        if parts[0] == "echo":
            print(" ".join(parts[1:]))
        else:
            print(f"{command}: command not found")


if __name__ == "__main__":
    main()
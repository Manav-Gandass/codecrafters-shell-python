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


def get_marker(index, total_jobs):
    if index == total_jobs - 1:
        return "+"
    elif index == total_jobs - 2:
        return "-"
    else:
        return " "


def reap_jobs(jobs):
    total_jobs = len(jobs)
    completed_jobs = []

    for index, job in enumerate(jobs):
        if job["process"].poll() is not None:
            marker = get_marker(index, total_jobs)

            command_text = job["command"]

            if command_text.endswith(" &"):
                command_text = command_text[:-2]

            print(
                f"[{job['job_number']}]{marker}  {'Done':<24}{command_text}"
            )

            completed_jobs.append(job)

    for job in completed_jobs:
        jobs.remove(job)


def next_job_number(jobs):
    if not jobs:
        return 1

    return max(job["job_number"] for job in jobs) + 1


def builtin_output(parts, builtins):
    if not parts:
        return ""

    if parts[0] == "echo":
        return " ".join(parts[1:]) + "\n"

    if parts[0] == "pwd":
        return os.getcwd() + "\n"

    if parts[0] == "type":
        if len(parts) > 1:
            target = parts[1]

            if target in builtins:
                return f"{target} is a shell builtin\n"

            path = find_executable(target)

            if path:
                return f"{target} is {path}\n"

            return f"{target}: not found\n"

    return ""


def main():
    builtins = ["echo", "exit", "type", "pwd", "cd", "jobs"]

    jobs = []

    while True:
        reap_jobs(jobs)

        sys.stdout.write("$ ")
        sys.stdout.flush()

        try:
            command = input()
        except EOFError:
            break

        if "|" in command:
            try:
                pipeline_commands = []

                for segment in command.split("|"):
                    parts = shlex.split(segment.strip(), posix=True)

                    if not parts:
                        pipeline_commands = []
                        break

                    pipeline_commands.append(parts)

                if not pipeline_commands:
                    continue

                processes = []
                previous_stdout = None

                for index, cmd_parts in enumerate(pipeline_commands):
                    path = find_executable(cmd_parts[0])

                    if not path:
                        processes = []
                        break

                    stdin_stream = previous_stdout

                    if index == len(pipeline_commands) - 1:
                        process = subprocess.Popen(
                            cmd_parts,
                            executable=path,
                            stdin=stdin_stream
                        )
                    else:
                        process = subprocess.Popen(
                            cmd_parts,
                            executable=path,
                            stdin=stdin_stream,
                            stdout=subprocess.PIPE
                        )

                    if previous_stdout is not None:
                        previous_stdout.close()

                    previous_stdout = process.stdout
                    processes.append(process)

                for process in processes:
                    process.wait()

            except ValueError:
                pass

            continue

        try:
            parts = shlex.split(command, posix=True)
        except ValueError:
            continue

        if not parts:
            continue

        background = False

        if parts[-1] == "&":
            background = True
            parts.pop()

        stdout_file = None
        stderr_file = None
        stdout_mode = "w"
        stderr_mode = "w"

        i = 0
        filtered = []

        while i < len(parts):
            if parts[i] in [">", "1>"]:
                stdout_file = parts[i + 1]
                stdout_mode = "w"
                i += 2

            elif parts[i] in [">>", "1>>"]:
                stdout_file = parts[i + 1]
                stdout_mode = "a"
                i += 2

            elif parts[i] == "2>":
                stderr_file = parts[i + 1]
                stderr_mode = "w"
                i += 2

            elif parts[i] == "2>>":
                stderr_file = parts[i + 1]
                stderr_mode = "a"
                i += 2

            else:
                filtered.append(parts[i])
                i += 1

        parts = filtered

        if not parts:
            continue

        stdout_handle = None
        stderr_handle = None

        if stdout_file:
            stdout_handle = open(stdout_file, stdout_mode)

        if stderr_file:
            stderr_handle = open(stderr_file, stderr_mode)

        if parts[0] == "exit" and (
            len(parts) == 1 or (len(parts) == 2 and parts[1] == "0")
        ):
            break

        if parts[0] == "echo":
            text = " ".join(parts[1:])

            if stdout_handle:
                print(text, file=stdout_handle)
            else:
                print(text)

        elif parts[0] == "pwd":
            text = os.getcwd()

            if stdout_handle:
                print(text, file=stdout_handle)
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
                    msg = f"cd: {parts[1]}: No such file or directory"

                    if stderr_handle:
                        print(msg, file=stderr_handle)
                    else:
                        print(msg)

        elif parts[0] == "jobs":
            total_jobs = len(jobs)
            completed_jobs = []

            for index, job in enumerate(jobs):
                marker = get_marker(index, total_jobs)

                if job["process"].poll() is None:
                    print(
                        f"[{job['job_number']}]{marker}  {'Running':<24}{job['command']}"
                    )
                else:
                    command_text = job["command"]

                    if command_text.endswith(" &"):
                        command_text = command_text[:-2]

                    print(
                        f"[{job['job_number']}]{marker}  {'Done':<24}{command_text}"
                    )

                    completed_jobs.append(job)

            for job in completed_jobs:
                jobs.remove(job)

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

                if stdout_handle:
                    print(text, file=stdout_handle)
                else:
                    print(text)

        else:
            path = find_executable(parts[0])

            if path:
                if background:
                    process = subprocess.Popen(
                        parts,
                        executable=path,
                        stdout=stdout_handle,
                        stderr=stderr_handle
                    )

                    job_number = next_job_number(jobs)

                    print(f"[{job_number}] {process.pid}")

                    jobs.append({
                        "job_number": job_number,
                        "pid": process.pid,
                        "command": command,
                        "process": process
                    })

                else:
                    subprocess.run(
                        parts,
                        executable=path,
                        stdout=stdout_handle,
                        stderr=stderr_handle
                    )

            else:
                msg = f"{parts[0]}: command not found"

                if stderr_handle:
                    print(msg, file=stderr_handle)
                else:
                    print(msg)

        if stdout_handle:
            stdout_handle.close()

        if stderr_handle:
            stderr_handle.close()


if __name__ == "__main__":
    main()




    if "|" in command:















        if "|" in command:
    try:
        pipeline_commands = []

        for segment in command.split("|"):
            parts = shlex.split(segment.strip(), posix=True)

            if not parts:
                pipeline_commands = []
                break

            pipeline_commands.append(parts)

        if not pipeline_commands:
            continue

        processes = []
        previous_stdout = None

        for index, cmd_parts in enumerate(pipeline_commands):
            path = find_executable(cmd_parts[0])

            if not path:
                processes = []
                break

            stdin_stream = previous_stdout

            if index == len(pipeline_commands) - 1:
                process = subprocess.Popen(
                    cmd_parts,
                    executable=path,
                    stdin=stdin_stream
                )
            else:
                process = subprocess.Popen(
                    cmd_parts,
                    executable=path,
                    stdin=stdin_stream,
                    stdout=subprocess.PIPE
                )

            if previous_stdout is not None:
                previous_stdout.close()

            previous_stdout = process.stdout
            processes.append(process)

        for process in processes:
            process.wait()

    except ValueError:
        pass

    continue
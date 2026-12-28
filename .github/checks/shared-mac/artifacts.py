# The names of the artifacts through which the Macs hand files to the coordinator.


# The artifact with the result of the test with the name.
def result_name(test_name: str) -> str:
    return f"result-{test_name}"


# The artifact with the output of the test with the name, which is also the name of its one file.
def log_name(test_name: str) -> str:
    return f"checks-macOS-{test_name}.txt"
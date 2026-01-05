# generate_all.py
import sys
import traceback
import importlib

# =====================================================
# GENERATORS IN EXECUTION ORDER
# =====================================================
GENERATORS = [
    ("Config Generator", "config_generator"),
    # ("MD Generator", "md_generator"),
    ("Prompt Generator", "prompt_generator"),
    ("Tool Generator", "tool_generator"),
    ("Brain Generator", "brain_generator"),
    ("Bedrock Client Generator", "client_generator"),
    ("Workflow Generator", "workflow_generator"),
    ("Agent Main/Test Generator", "main_function_generator"),
]


def run_generator(label: str, module_name: str):
    print(f"\n▶ Running: {label}")
    try:
        module = importlib.import_module(module_name)

        # If generator exposes main(), call it
        if hasattr(module, "main"):
            module.main()

        print(f"✔ Completed: {label}")

    except Exception:
        print(f"\n✖ FAILED: {label}")
        print(f"Module: {module_name}")
        traceback.print_exc()
        sys.exit(1)


def main():
    print("\n==============================")
    print(" AGENT CODEGEN PIPELINE START ")
    print("==============================")

    for label, module_name in GENERATORS:
        run_generator(label, module_name)

    print("\n==============================")
    print(" AGENT CODEGEN PIPELINE DONE  ")
    print("==============================")
    print("\nAll agent artifacts generated successfully.")


if __name__ == "__main__":
    main()

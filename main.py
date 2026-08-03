import argparse
from src.runner import run_client_report


def main():
    parser = argparse.ArgumentParser(description="Run Logpoint monthly report queries for a client.")
    parser.add_argument(
        "--config",
        required=True,
        help="Path to client config YAML, e.g. config/acme_client.yaml",
    )
    args = parser.parse_args()

    run_client_report(config_path=args.config)


if __name__ == "__main__":
    main()
import argparse
from orchestrator import Orchestrator
from zindi_client import ZindiClient, ZindiError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Zindi runtime: discover competitions, enroll, download data, train a baseline, and submit predictions."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    discover = subparsers.add_parser("discover", help="List open competitions")
    discover.add_argument("--limit", type=int, default=10, help="Max competitions to print")

    enroll = subparsers.add_parser("enroll", help="Enroll in a competition")
    enroll.add_argument("competition", help="Competition slug")

    download = subparsers.add_parser("download", help="Download competition files")
    download.add_argument("competition", help="Competition slug")
    download.add_argument(
        "--out-dir",
        default="runtime/artifacts/data",
        help="Directory to store downloaded files",
    )

    inspect_cmd = subparsers.add_parser("inspect", help="Inspect a competition and infer template/metric/task")
    inspect_cmd.add_argument("competition", help="Competition slug")
    inspect_cmd.add_argument(
        "--out-dir",
        default="runtime/artifacts",
        help="Artifact output directory",
    )

    train = subparsers.add_parser("train", help="Train a competition baseline")
    train.add_argument("competition", help="Competition slug")
    train.add_argument(
        "--out-dir",
        default="runtime/artifacts",
        help="Artifact output directory",
    )

    submit = subparsers.add_parser("submit", help="Submit a prepared CSV")
    submit.add_argument("competition", help="Competition slug")
    submit.add_argument("submission_file", help="Path to CSV submission file")
    submit.add_argument(
        "--message",
        default="Automated baseline submission",
        help="Submission description/message",
    )

    run = subparsers.add_parser(
        "run",
        help="Enroll, download, train, generate submission, and submit in one flow",
    )
    run.add_argument("competition", help="Competition slug")
    run.add_argument(
        "--out-dir",
        default="runtime/artifacts",
        help="Artifact output directory",
    )
    run.add_argument(
        "--message",
        default="Automated baseline submission",
        help="Submission description/message",
    )

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    try:
        client = ZindiClient.from_env()
        client.login()
        orchestrator = Orchestrator(client=client)

        if args.command == "discover":
            competitions = client.list_open_competitions(limit=args.limit)
            if not competitions:
                print("No open competitions found.")
                return 0
            for idx, competition in enumerate(competitions, start=1):
                print(
                    f"{idx}. {competition['title']} | slug={competition['slug']} | url={competition['url']}"
                )
            return 0

        if args.command == "enroll":
            result = client.join_competition(args.competition)
            print(result)
            return 0

        if args.command == "download":
            files = client.download_competition_files(args.competition, args.out_dir)
            print(f"Downloaded {len(files)} files")
            for file_path in files:
                print(file_path)
            return 0

        if args.command == "inspect":
            result = orchestrator.inspect_competition(args.competition, args.out_dir, write_config=True)
            print(f"Competition: {result['competition']}")
            print(f"Title: {result['title']}")
            print(f"Task type: {result['task_type']}")
            print(f"Template: {result['template']}")
            print(f"Metric: {result['metric']}")
            print(f"Run dir: {result['run_dir']}")
            print(f"Config path: {result['config_path']}")
            if result.get('submission_limits'):
                print(f"Submission limits: {result['submission_limits']}")
            return 0

        if args.command == "train":
            result = orchestrator.train_only(args.competition, args.out_dir)
            print(f"Best CV score: {result['score']}")
            print(f"Metric: {result['metric']}")
            print(f"Template: {result['template']}")
            print(f"Task type: {result['task_type']}")
            print(f"Submission file: {result['submission_file']}")
            return 0

        if args.command == "submit":
            result = client.submit_prediction(
                args.competition,
                args.submission_file,
                message=args.message,
            )
            print(result)
            return 0

        if args.command == "run":
            result = orchestrator.run_full_cycle(
                competition_slug=args.competition,
                artifact_root=args.out_dir,
                submission_message=args.message,
            )
            print("Run completed")
            for key, value in result.items():
                print(f"{key}: {value}")
            return 0

    except ZindiError as exc:
        print(f"Zindi error: {exc}")
        return 2
    except Exception as exc:
        print(f"Unhandled error: {exc}")
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

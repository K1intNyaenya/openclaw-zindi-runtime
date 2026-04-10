from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional

from challenges.parser import summarize_competition_html
from challenges.infer import infer_competition_profile
from config.generator import write_inferred_competition_config
from templates.loader import merge_runtime_config
from pipeline.data import load_dataset_metadata, prepare_competition_dataset
from pipeline.train import train_model
from pipeline.ensemble import ensemble_predict
from pipeline.evaluate import choose_metric_name
from pipeline.submission import validate_submission_file
from storage.inspection import write_inspection_summary
from storage.runs import write_run_summary
from zindi_client import ZindiClient


@dataclass
class RunArtifacts:
    competition_slug: str
    data_dir: Path
    run_dir: Path
    submission_file: Path
    score: float
    metric: str
    challenge_summary: Dict
    inferred_profile: Dict
    runtime_config: Dict


class Orchestrator:
    def __init__(self, client: ZindiClient):
        self.client = client

    def inspect_competition(self, competition_slug: str, artifact_root: str, write_config: bool = True) -> Dict[str, str | float]:
        artifact_root_path = Path(artifact_root)
        run_dir = artifact_root_path / "inspections" / competition_slug
        run_dir.mkdir(parents=True, exist_ok=True)

        competition_html = self.client.get_competition_page(competition_slug)
        challenge_summary = summarize_competition_html(
            html=competition_html,
            competition_slug=competition_slug,
            run_dir=str(run_dir),
        )
        inferred_profile = infer_competition_profile(challenge_summary, dataset_metadata={})
        config_path = None
        if write_config:
            config_path = write_inferred_competition_config(
                competition_slug,
                inferred_profile,
                dataset_metadata={},
                overwrite=False,
            )

        inspection_payload = {
            "competition": competition_slug,
            "run_dir": str(run_dir),
            "title": challenge_summary.get("title"),
            "task_type": inferred_profile.get("task_type"),
            "metric": inferred_profile.get("metric_name"),
            "template": inferred_profile.get("template_name"),
            "submission_limits": inferred_profile.get("submission_limits", []),
            "config_path": str(config_path) if config_path else None,
            "confidence_notes": inferred_profile.get("confidence_notes", []),
        }
        write_inspection_summary(str(run_dir), inspection_payload)
        return inspection_payload

    def train_only(self, competition_slug: str, artifact_root: str) -> Dict[str, str | float]:
        artifacts = self._prepare_and_train(competition_slug, artifact_root)
        return {
            "competition": artifacts.competition_slug,
            "data_dir": str(artifacts.data_dir),
            "run_dir": str(artifacts.run_dir),
            "submission_file": str(artifacts.submission_file),
            "score": artifacts.score,
            "metric": artifacts.metric,
            "template": artifacts.runtime_config.get("template_name"),
            "task_type": artifacts.runtime_config.get("task_type"),
        }

    def run_full_cycle(
        self,
        competition_slug: str,
        artifact_root: str,
        submission_message: str,
    ) -> Dict[str, str | float]:
        self.client.join_competition(competition_slug)
        artifacts = self._prepare_and_train(competition_slug, artifact_root)
        submission_result = self.client.submit_prediction(
            competition_slug,
            str(artifacts.submission_file),
            message=submission_message,
        )
        return {
            "competition": artifacts.competition_slug,
            "data_dir": str(artifacts.data_dir),
            "run_dir": str(artifacts.run_dir),
            "submission_file": str(artifacts.submission_file),
            "score": artifacts.score,
            "metric": artifacts.metric,
            "template": artifacts.runtime_config.get("template_name"),
            "task_type": artifacts.runtime_config.get("task_type"),
            "submission_result": submission_result,
        }

    def _prepare_and_train(self, competition_slug: str, artifact_root: str) -> RunArtifacts:
        artifact_root_path = Path(artifact_root)
        data_dir = artifact_root_path / "data" / competition_slug
        run_dir = artifact_root_path / "runs" / competition_slug
        run_dir.mkdir(parents=True, exist_ok=True)

        competition_html = self.client.get_competition_page(competition_slug)
        challenge_summary = summarize_competition_html(
            html=competition_html,
            competition_slug=competition_slug,
            run_dir=str(run_dir),
        )

        preliminary_profile = infer_competition_profile(challenge_summary, dataset_metadata={})

        self.client.download_competition_files(competition_slug, str(data_dir))
        initial_runtime_config = merge_runtime_config(
            template_name=preliminary_profile["template_name"],
            slug=competition_slug,
            inferred_profile=preliminary_profile,
        )
        bundle = prepare_competition_dataset(
            str(data_dir),
            run_dir=str(run_dir),
            config=initial_runtime_config,
        )
        dataset_metadata = load_dataset_metadata(str(run_dir))
        inferred_profile = infer_competition_profile(challenge_summary, dataset_metadata=dataset_metadata)
        config_path = write_inferred_competition_config(
            competition_slug,
            inferred_profile,
            dataset_metadata=dataset_metadata,
            overwrite=False,
        )

        runtime_config = merge_runtime_config(
            template_name=inferred_profile["template_name"],
            slug=competition_slug,
            inferred_profile=inferred_profile,
        )

        models, score, oof_metric = train_model(
            X=bundle.X_train,
            y=bundle.y_train,
            task_type=runtime_config.get("task_type", bundle.task_type),
            metric_name=runtime_config.get("metric_name", bundle.metric_name),
            categorical_features=bundle.categorical_features,
            model_name=runtime_config.get("model_name", "lightgbm"),
        )

        predictions = ensemble_predict(
            models=models,
            X_test=bundle.X_test,
            task_type=runtime_config.get("task_type", bundle.task_type),
        )
        submission_file = bundle.build_submission(predictions)
        validate_submission_file(str(submission_file), str(bundle.sample_submission_path))

        metric = choose_metric_name(
            runtime_config.get("task_type", bundle.task_type),
            requested_metric=runtime_config.get("metric_name", bundle.metric_name),
        )

        write_run_summary(
            str(run_dir),
            {
                "competition": competition_slug,
                "score": float(score if oof_metric is None else oof_metric),
                "metric": metric,
                "challenge_summary": challenge_summary,
                "inferred_profile": inferred_profile,
                "runtime_config": runtime_config,
                "submission_file": str(submission_file),
                "config_path": str(config_path),
            },
        )

        return RunArtifacts(
            competition_slug=competition_slug,
            data_dir=data_dir,
            run_dir=run_dir,
            submission_file=submission_file,
            score=float(score if oof_metric is None else oof_metric),
            metric=metric,
            challenge_summary=challenge_summary,
            inferred_profile=inferred_profile,
            runtime_config=runtime_config,
        )

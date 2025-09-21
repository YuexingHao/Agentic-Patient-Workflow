#!/usr/bin/env python3
"""
Main training script for Novitas healthcare models.

This script supports training different model families (bert-small, gpt-light)
on various healthcare datasets using Hydra for configuration management.
"""

import logging
import os
from pathlib import Path
from typing import Any, Dict

import hydra
import mlflow
import torch
from datasets import load_dataset
from dotenv import load_dotenv
from omegaconf import DictConfig, OmegaConf
from transformers import AutoModelForSequenceClassification, AutoTokenizer, DataCollatorWithPadding, Trainer, TrainingArguments

try:
    import wandb  # type: ignore
except Exception:  # pragma: no cover
    wandb = None

try:
    from openai import OpenAI  # type: ignore
except Exception:  # pragma: no cover
    OpenAI = None

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class NovitasTrainer:
    """Main training class for Novitas healthcare models."""

    def __init__(self, training_configuration: DictConfig):
        self.training_configuration = training_configuration
        self.healthcare_model_family = training_configuration.experiment
        self.model_output_directory = Path(f"models/{self.healthcare_model_family}")
        self.model_output_directory.mkdir(parents=True, exist_ok=True)

        # Set up MLflow
        mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000"))
        mlflow.set_experiment(os.getenv("MLFLOW_EXPERIMENT_NAME", "novitas-healthcare"))

    def load_datasets(self) -> Dict[str, Any]:
        """Load datasets for the specified model family."""
        logger.info(f"Loading datasets for model family: {self.healthcare_model_family}")

        healthcare_datasets = {}

        if self.healthcare_model_family == "bert-small":
            # Load specialized datasets for small models
            healthcare_categories = ["medication-info", "symptom-data"]
        elif self.healthcare_model_family == "gpt-light":
            # Load all datasets for large models
            healthcare_categories = ["medication-info", "symptom-data", "provider-directory", "epidemiology"]
        else:
            raise ValueError(f"Unknown model family: {self.healthcare_model_family}")

        for healthcare_category in healthcare_categories:
            dataset_directory_path = f"datasets/{healthcare_category}"
            if Path(dataset_directory_path).exists():
                try:
                    healthcare_dataset = load_dataset("arrow", data_dir=dataset_directory_path)
                    healthcare_datasets[healthcare_category] = healthcare_dataset
                    logger.info(f"Loaded dataset: {healthcare_category}")
                except Exception as e:
                    logger.warning(f"Failed to load dataset {healthcare_category}: {e}")

        return healthcare_datasets

    def prepare_model_and_tokenizer(self):
        """Prepare model and tokenizer based on configuration."""
        logger.info(f"Preparing model: {self.training_configuration.model.name}")

        # Load tokenizer
        self.healthcare_tokenizer = AutoTokenizer.from_pretrained(self.training_configuration.model.name, use_fast=True)

        # Add padding token if not present
        if self.healthcare_tokenizer.pad_token is None:
            self.healthcare_tokenizer.pad_token = self.healthcare_tokenizer.eos_token

        # Load model
        self.healthcare_model = AutoModelForSequenceClassification.from_pretrained(
            self.training_configuration.model.name, num_labels=self.training_configuration.model.num_labels, trust_remote_code=True
        )

        logger.info(f"Model loaded: {self.training_configuration.model.name}")

    def tokenize_function(self, text_examples):
        """Tokenize text data."""
        return self.healthcare_tokenizer(
            text_examples["text"], padding="max_length", truncation=True, max_length=self.training_configuration.model.max_length
        )

    def prepare_training_data(self, healthcare_datasets: Dict[str, Any]):
        """Prepare training data from multiple datasets."""
        logger.info("Preparing training data...")

        # Combine datasets if multiple categories
        if len(healthcare_datasets) > 1:
            combined_training_data = []
            combined_validation_data = []

            for healthcare_category, healthcare_dataset in healthcare_datasets.items():
                if "train" in healthcare_dataset:
                    for training_item in healthcare_dataset["train"]:
                        training_item["category"] = healthcare_category
                        combined_training_data.append(training_item)

                if "validation" in healthcare_dataset:
                    for validation_item in healthcare_dataset["validation"]:
                        validation_item["category"] = healthcare_category
                        combined_validation_data.append(validation_item)

            # Create combined datasets
            from datasets import Dataset

            training_dataset = Dataset.from_list(combined_training_data)
            validation_dataset = Dataset.from_list(combined_validation_data)
        else:
            # Single dataset
            healthcare_category = list(healthcare_datasets.keys())[0]
            healthcare_dataset = healthcare_datasets[healthcare_category]
            training_dataset = healthcare_dataset["train"]
            validation_dataset = healthcare_dataset["validation"]

        # Tokenize datasets
        train_dataset = training_dataset.map(self.tokenize_function, batched=True, remove_columns=training_dataset.column_names)

        val_dataset = validation_dataset.map(self.tokenize_function, batched=True, remove_columns=validation_dataset.column_names)

        return train_dataset, val_dataset

    def setup_training_arguments(self) -> TrainingArguments:
        """Set up training arguments."""
        report_to_targets = []
        if self.training_configuration.training.get("use_mlflow", False):
            report_to_targets.append("mlflow")
        if self.training_configuration.training.get("use_wandb", False):
            report_to_targets.append("wandb")

        return TrainingArguments(
            output_dir=str(self.model_output_directory),
            num_train_epochs=self.training_configuration.training.epochs,
            per_device_train_batch_size=self.training_configuration.training.batch_size,
            per_device_eval_batch_size=self.training_configuration.training.batch_size,
            learning_rate=self.training_configuration.training.learning_rate,
            weight_decay=self.training_configuration.training.weight_decay,
            warmup_steps=self.training_configuration.training.warmup_steps,
            logging_steps=self.training_configuration.training.logging_steps,
            evaluation_strategy="steps",
            eval_steps=self.training_configuration.training.eval_steps,
            save_steps=self.training_configuration.training.save_steps,
            load_best_model_at_end=True,
            metric_for_best_model="eval_loss",
            greater_is_better=False,
            push_to_hub=False,
            report_to=report_to_targets or None,
        )

    def run_openai_fine_tune(self) -> None:
        """Run OpenAI fine-tuning job and persist resulting model id."""
        if OpenAI is None:
            raise RuntimeError("OpenAI SDK not installed. Please `pip install openai`.")

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is not set in environment.")

        base_model = self.training_configuration.openai.base_model
        training_category = self.training_configuration.openai.training_category
        suffix = self.training_configuration.openai.get("suffix", "novitas")
        poll_seconds = int(self.training_configuration.openai.get("poll_seconds", 10))

        train_path = Path(f"datasets/{training_category}/train/train.jsonl")
        val_path = Path(f"datasets/{training_category}/validation/validation.jsonl")

        if not train_path.exists():
            raise FileNotFoundError(
                f"Training data not found for OpenAI fine-tune: {train_path}. "
                "Expected JSONL in OpenAI fine-tuning format (chat messages or prompt/completion)."
            )

        client = OpenAI(api_key=api_key)

        logger.info("Uploading training file to OpenAI: %s", train_path)
        train_file = client.files.create(file=open(str(train_path), "rb"), purpose="fine-tune")

        val_file_id = None
        if val_path.exists():
            logger.info("Uploading validation file to OpenAI: %s", val_path)
            val_file = client.files.create(file=open(str(val_path), "rb"), purpose="fine-tune")
            val_file_id = val_file.id

        logger.info("Creating OpenAI fine-tuning job on base model '%s'...", base_model)
        job = client.fine_tuning.jobs.create(
            training_file=train_file.id,
            validation_file=val_file_id,
            model=base_model,
            suffix=suffix,
        )

        job_id = job.id
        logger.info("Fine-tuning job created: %s", job_id)

        # Optionally log to W&B
        if self.training_configuration.training.get("use_wandb", False) and wandb is not None:
            try:
                wandb.log({"openai_ft_job_id": job_id, "openai_base_model": base_model})
            except Exception:  # pragma: no cover
                pass

        # Poll for completion
        import time

        status = job.status
        while status in ("queued", "running"):
            logger.info("Fine-tune job status: %s", status)
            time.sleep(poll_seconds)
            job = client.fine_tuning.jobs.retrieve(job_id)
            status = job.status

        if status != "succeeded":
            logger.error("Fine-tune job failed with status: %s", status)
            raise RuntimeError(f"OpenAI fine-tune failed: status={status}")

        fine_tuned_model = job.fine_tuned_model
        logger.info("Fine-tune succeeded. Model id: %s", fine_tuned_model)

        # Persist model id for downstream inference
        out_dir = Path("models/openai")
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "model_id.txt").write_text(fine_tuned_model + "\n", encoding="utf-8")

        if self.training_configuration.training.get("use_wandb", False) and wandb is not None:
            try:
                wandb.log({"openai_fine_tuned_model": fine_tuned_model})
            except Exception:  # pragma: no cover
                pass

    def train(self):
        """Main training loop."""
        logger.info(f"Starting training for model family: {self.healthcare_model_family}")

        # If OpenAI fine-tuning is enabled, run it and return
        if getattr(self.training_configuration, "openai", None) and self.training_configuration.openai.get("enabled", False):
            logger.info("OpenAI fine-tuning enabled in config. Launching hosted fine-tune.")
            # Optional W&B run init
            if self.training_configuration.training.get("use_wandb", False) and wandb is not None:
                try:
                    wandb_project = os.getenv("WANDB_PROJECT", "novitas-healthcare")
                    wandb_entity = os.getenv("WANDB_ENTITY")
                    wandb_run_name = f"openai-ft-{self.training_configuration.openai.base_model}"
                    wandb.init(project=wandb_project, entity=wandb_entity, name=wandb_run_name, config=OmegaConf.to_container(self.training_configuration, resolve=True))
                except Exception:  # pragma: no cover
                    pass

            self.run_openai_fine_tune()

            if self.training_configuration.training.get("use_wandb", False) and wandb is not None:
                try:
                    wandb.finish()
                except Exception:  # pragma: no cover
                    pass
            return

        # Load datasets
        datasets = self.load_datasets()
        if not datasets:
            raise ValueError("No datasets found for training")

        # Prepare model and tokenizer
        self.prepare_model_and_tokenizer()

        # Prepare training data
        train_dataset, val_dataset = self.prepare_training_data(datasets)

        # Set up training arguments
        training_args = self.setup_training_arguments()

        # Data collator
        data_collator = DataCollatorWithPadding(tokenizer=self.healthcare_tokenizer)

        # Initialize trainer
        trainer = Trainer(
            model=self.healthcare_model,
            args=training_args,
            train_dataset=train_dataset,
            eval_dataset=val_dataset,
            tokenizer=self.healthcare_tokenizer,
            data_collator=data_collator,
        )

        # Start training
        logger.info("Starting training...")
        # Optional: initialize Weights & Biases
        if self.training_configuration.training.get("use_wandb", False) and wandb is not None:
            try:
                wandb_project = os.getenv("WANDB_PROJECT", "novitas-healthcare")
                wandb_entity = os.getenv("WANDB_ENTITY")
                wandb_run_name = f"{self.healthcare_model_family}-training"
                wandb.init(
                    project=wandb_project,
                    entity=wandb_entity,
                    name=wandb_run_name,
                    config=OmegaConf.to_container(self.training_configuration, resolve=True),
                )
                # Watch model gradients/parameters
                wandb.watch(self.healthcare_model, log="gradients", log_freq=self.training_configuration.training.logging_steps)
            except Exception as e:  # pragma: no cover
                logger.warning(f"W&B initialization failed: {e}")
        with mlflow.start_run(run_name=f"{self.healthcare_model_family}-training"):
            # Log parameters
            mlflow.log_params(OmegaConf.to_container(self.training_configuration, resolve=True))

            # Train the model
            trainer.train()

            # Evaluate the model
            eval_results = trainer.evaluate()
            logger.info(f"Evaluation results: {eval_results}")

            # Log metrics
            mlflow.log_metrics(eval_results)
            # Also log to W&B if enabled
            if self.training_configuration.training.get("use_wandb", False) and wandb is not None:
                try:
                    wandb.log(eval_results)
                except Exception as e:  # pragma: no cover
                    logger.warning(f"W&B metric logging failed: {e}")

            # Save the model
            trainer.save_model()
            self.healthcare_tokenizer.save_pretrained(self.model_output_directory)

            # Log model artifacts
            mlflow.log_artifacts(str(self.model_output_directory), "model")

        logger.info(f"Training completed. Model saved to: {self.model_output_directory}")
        # Close W&B run if opened
        if self.training_configuration.training.get("use_wandb", False) and wandb is not None:
            try:
                wandb.finish()
            except Exception:  # pragma: no cover
                pass


@hydra.main(version_base=None, config_path="../experiments", config_name="config")
def main(cfg: DictConfig):
    """Main entry point for training."""
    logger.info(f"Configuration: {OmegaConf.to_yaml(cfg)}")

    trainer = NovitasTrainer(cfg)
    trainer.train()


if __name__ == "__main__":
    main()

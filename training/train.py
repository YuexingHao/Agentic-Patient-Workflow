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
            report_to=["mlflow"] if self.training_configuration.training.use_mlflow else None,
        )

    def train(self):
        """Main training loop."""
        logger.info(f"Starting training for model family: {self.healthcare_model_family}")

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

            # Save the model
            trainer.save_model()
            self.healthcare_tokenizer.save_pretrained(self.model_output_directory)

            # Log model artifacts
            mlflow.log_artifacts(str(self.model_output_directory), "model")

        logger.info(f"Training completed. Model saved to: {self.model_output_directory}")


@hydra.main(version_base=None, config_path="../experiments", config_name="config")
def main(cfg: DictConfig):
    """Main entry point for training."""
    logger.info(f"Configuration: {OmegaConf.to_yaml(cfg)}")

    trainer = NovitasTrainer(cfg)
    trainer.train()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Main training script for Novitas healthcare models.

This script supports training different model families (bert-small, gpt-light)
on various healthcare datasets using Hydra for configuration management.
"""

import logging
import os
from pathlib import Path
from typing import Dict, Any

import hydra
import mlflow
import torch
from datasets import load_dataset
from dotenv import load_dotenv
from omegaconf import DictConfig, OmegaConf
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    Trainer,
    TrainingArguments,
    DataCollatorWithPadding
)

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class NovitasTrainer:
    """Main training class for Novitas healthcare models."""

    def __init__(self, config: DictConfig):
        self.config = config
        self.model_family = config.experiment
        self.output_dir = Path(f"models/{self.model_family}")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Set up MLflow
        mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000"))
        mlflow.set_experiment(os.getenv("MLFLOW_EXPERIMENT_NAME", "novitas-healthcare"))

    def load_datasets(self) -> Dict[str, Any]:
        """Load datasets for the specified model family."""
        logger.info(f"Loading datasets for model family: {self.model_family}")
        
        datasets = {}
        
        if self.model_family == "bert-small":
            # Load specialized datasets for small models
            categories = ["medication-info", "symptom-data"]
        elif self.model_family == "gpt-light":
            # Load all datasets for large models
            categories = ["medication-info", "symptom-data", "provider-directory", "epidemiology"]
        else:
            raise ValueError(f"Unknown model family: {self.model_family}")
        
        for category in categories:
            dataset_path = f"datasets/{category}"
            if Path(dataset_path).exists():
                try:
                    dataset = load_dataset("arrow", data_dir=dataset_path)
                    datasets[category] = dataset
                    logger.info(f"Loaded dataset: {category}")
                except Exception as e:
                    logger.warning(f"Failed to load dataset {category}: {e}")
        
        return datasets

    def prepare_model_and_tokenizer(self):
        """Prepare model and tokenizer based on configuration."""
        logger.info(f"Preparing model: {self.config.model.name}")
        
        # Load tokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(
            self.config.model.name,
            use_fast=True
        )
        
        # Add padding token if not present
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        
        # Load model
        self.model = AutoModelForSequenceClassification.from_pretrained(
            self.config.model.name,
            num_labels=self.config.model.num_labels,
            trust_remote_code=True
        )
        
        logger.info(f"Model loaded: {self.config.model.name}")

    def tokenize_function(self, examples):
        """Tokenize text data."""
        return self.tokenizer(
            examples["text"],
            padding="max_length",
            truncation=True,
            max_length=self.config.training.max_length
        )

    def prepare_training_data(self, datasets: Dict[str, Any]):
        """Prepare training data from multiple datasets."""
        logger.info("Preparing training data...")
        
        # Combine datasets if multiple categories
        if len(datasets) > 1:
            combined_train = []
            combined_val = []
            
            for category, dataset in datasets.items():
                if "train" in dataset:
                    for item in dataset["train"]:
                        item["category"] = category
                        combined_train.append(item)
                
                if "validation" in dataset:
                    for item in dataset["validation"]:
                        item["category"] = category
                        combined_val.append(item)
            
            # Create combined datasets
            from datasets import Dataset
            train_dataset = Dataset.from_list(combined_train)
            val_dataset = Dataset.from_list(combined_val)
        else:
            # Single dataset
            category = list(datasets.keys())[0]
            dataset = datasets[category]
            train_dataset = dataset["train"]
            val_dataset = dataset["validation"]
        
        # Tokenize datasets
        train_dataset = train_dataset.map(
            self.tokenize_function,
            batched=True,
            remove_columns=train_dataset.column_names
        )
        
        val_dataset = val_dataset.map(
            self.tokenize_function,
            batched=True,
            remove_columns=val_dataset.column_names
        )
        
        return train_dataset, val_dataset

    def setup_training_arguments(self) -> TrainingArguments:
        """Set up training arguments."""
        return TrainingArguments(
            output_dir=str(self.output_dir),
            num_train_epochs=self.config.training.epochs,
            per_device_train_batch_size=self.config.training.batch_size,
            per_device_eval_batch_size=self.config.training.batch_size,
            learning_rate=self.config.training.learning_rate,
            weight_decay=self.config.training.weight_decay,
            warmup_steps=self.config.training.warmup_steps,
            logging_steps=self.config.training.logging_steps,
            evaluation_strategy="steps",
            eval_steps=self.config.training.eval_steps,
            save_steps=self.config.training.save_steps,
            load_best_model_at_end=True,
            metric_for_best_model="eval_loss",
            greater_is_better=False,
            push_to_hub=False,
            report_to=["mlflow"] if self.config.training.use_mlflow else None,
        )

    def train(self):
        """Main training loop."""
        logger.info(f"Starting training for model family: {self.model_family}")
        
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
        data_collator = DataCollatorWithPadding(tokenizer=self.tokenizer)
        
        # Initialize trainer
        trainer = Trainer(
            model=self.model,
            args=training_args,
            train_dataset=train_dataset,
            eval_dataset=val_dataset,
            tokenizer=self.tokenizer,
            data_collator=data_collator,
        )
        
        # Start training
        logger.info("Starting training...")
        with mlflow.start_run(run_name=f"{self.model_family}-training"):
            # Log parameters
            mlflow.log_params(OmegaConf.to_container(self.config, resolve=True))
            
            # Train the model
            trainer.train()
            
            # Evaluate the model
            eval_results = trainer.evaluate()
            logger.info(f"Evaluation results: {eval_results}")
            
            # Log metrics
            mlflow.log_metrics(eval_results)
            
            # Save the model
            trainer.save_model()
            self.tokenizer.save_pretrained(self.output_dir)
            
            # Log model artifacts
            mlflow.log_artifacts(str(self.output_dir), "model")
        
        logger.info(f"Training completed. Model saved to: {self.output_dir}")


@hydra.main(version_base=None, config_path="../experiments", config_name="config")
def main(cfg: DictConfig):
    """Main entry point for training."""
    logger.info(f"Configuration: {OmegaConf.to_yaml(cfg)}")
    
    trainer = NovitasTrainer(cfg)
    trainer.train()


if __name__ == "__main__":
    main() 
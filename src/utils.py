"""Utility functions for file verification, logging, and common operations."""

import os
from typing import List
import pandas as pd


def validate_file_exists(file_path: str) -> None:
    """Validates that a file exists and is not empty.

    Args:
        file_path (str): Absolute path to the file.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the file is empty.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Required file does not exist: {file_path}")
    if os.path.getsize(file_path) == 0:
        raise ValueError(f"Required file is empty: {file_path}")


def validate_dataframe_columns(df: pd.DataFrame, required_columns: List[str], df_name: str = "DataFrame") -> None:
    """Validates that a Pandas DataFrame contains the required columns.

    Args:
        df (pd.DataFrame): The DataFrame to check.
        required_columns (List[str]): List of column names that must be present.
        df_name (str): Label for error messages.

    Raises:
        ValueError: If the DataFrame is empty or missing columns.
    """
    if df.empty:
        raise ValueError(f"Validation failed: {df_name} is empty.")
    
    missing = [col for col in required_columns if col not in df.columns]
    if missing:
        raise ValueError(f"Validation failed: {df_name} is missing columns: {missing}")


def format_currency(val: float) -> str:
    """Formats a float value as Indian Rupees (INR) format.

    Args:
        val (float): Numeric currency value.

    Returns:
        str: Formatted string, e.g., 'INR 100,000.00'
    """
    return f"INR {val:,.2f}"

"""Main execution script for the Financial Market Microstructure Analysis pipeline.

Orchestrates Tasks 1 to 4 sequentially to generate all required outputs.
"""

import time
import sys

from src.task1_etl import run_etl_pipeline
from src.task2_strategy import run_strategy_pipeline
from src.task3_visualization import generate_dashboard
from src.task4_exchange_map import create_activity_map


def main() -> None:
    """Runs the complete end-to-end pipeline."""
    print("=" * 60)
    print("Financial Market Microstructure Analysis Pipeline")
    print("=" * 60)
    
    start_time = time.time()
    
    try:
        # Task 1: ETL Pipeline
        print("\n--- PHASE 1: Running ETL Pipeline ---")
        run_etl_pipeline()
        
        # Task 2: Moving Average Strategy Simulation
        print("\n--- PHASE 2: Running Moving Average Strategy Simulation ---")
        run_strategy_pipeline()
        
        # Task 3: Professional Market Visualization Dashboard
        print("\n--- PHASE 3: Generating Market Visualization Dashboard ---")
        generate_dashboard()
        
        # Task 4: Exchange Activity Map
        print("\n--- PHASE 4: Generating Exchange Activity Map ---")
        create_activity_map()
        
        end_time = time.time()
        duration = end_time - start_time
        
        print("\n" + "=" * 60)
        print("Pipeline Execution Completed Successfully!")
        print(f"Total time elapsed: {duration:.2f} seconds")
        print("=" * 60 + "\n")
        
    except Exception as e:
        print("\n" + "!" * 60)
        print("PIPELINE RUN FAILED WITH ERROR:")
        print(str(e))
        print("!" * 60 + "\n")
        sys.exit(1)


if __name__ == '__main__':
    main()

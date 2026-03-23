# Pollution Data Pipeline

A comprehensive data pipeline for ingestion, cleaning, transformation, and analysis of air pollution measurement data.

## Overview

This project provides an end-to-end solution for processing air quality and pollution data from multiple monitoring stations. The pipeline handles data validation, standardization, outlier detection, and calculation of various environmental metrics.

## Project Structure

```
pollution-data-pipeline/
├── data/
│   ├── raw/                    # Raw input data
│   ├── cleaned/                # Cleaned intermediate data
│   ├── processed/              # Final processed data
│   └── audit/                  # Audit logs
├── src/
│   ├── ingestion/              # Data loading modules
│   ├── cleaning/               # Data cleaning modules
│   ├── transformation/         # Data transformation modules
│   └── pipeline/               # Pipeline orchestration
├── notebooks/                  # Jupyter notebooks for exploration
├── tests/                      # Unit tests
├── config/                     # Configuration files
├── main.py                     # Main entry point
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

## Installation

1. Clone the repository
2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

Run the complete pipeline:
```bash
python main.py --raw-data data/raw/pollution_raw.csv --output data/processed/analytics_dataset.csv
```

Or use the default paths:
```bash
python main.py
```

## Pipeline Stages

### 1. Data Ingestion
- Load raw pollution data from CSV files
- Location: `src/ingestion/load_data.py`

### 2. Data Cleaning
- **DateTime Cleaning**: Standardize timestamp formats
- **Unit Standardization**: Ensure consistent measurement units
- **Status Cleaning**: Standardize facility operational status
- **Outlier Detection**: Identify anomalous measurements
- **Audit Logging**: Track all operations

### 3. Data Transformation
- **AQI Calculation**: Compute Air Quality Index
- **Emission Load**: Calculate weighted pollutant load
- **Compliance Rate**: Evaluate regulatory compliance
- **Rolling Metrics**: Compute time-series statistics

### 4. Output
Processed data saved to `data/processed/analytics_dataset.csv`

## Configuration

Edit `config/config.yaml` to customize:
- Data paths
- Cleaning parameters
- Transformation weights and standards
- Logging settings

## Pollutants Tracked

- PM2.5 (Particulate Matter 2.5 µm)
- PM10 (Particulate Matter 10 µm)
- NO₂ (Nitrogen Dioxide)
- SO₂ (Sulfur Dioxide)
- CO (Carbon Monoxide)
- O₃ (Ozone)

## Testing

Run unit tests:
```bash
python -m pytest tests/
```

## Metrics Calculated

### Air Quality Index (AQI)
Health-based classification of air quality

### Emission Load
Weighted sum of all pollutant concentrations

### Compliance Rate
Percentage of measurements meeting WHO air quality guidelines

### Rolling Metrics
24-hour rolling averages and standard deviations

## Audit Trail

All pipeline operations are logged to `data/audit/audit_trail.csv` including:
- Timestamp of operation
- Operation name
- Success/failure status
- Record count
- Duration in milliseconds
- Error messages (if any)

## Future Enhancements

- [ ] Real-time data streaming support
- [ ] Machine learning-based anomaly detection
- [ ] Web dashboard for visualization
- [ ] Interactive reporting
- [ ] Data quality metrics dashboard

## License

MIT License

## Contact

For questions or issues, please open an issue in the repository.

# Business Intelligence Project – Data Warehouse, ETL & Dashboard

## Description
This project aims to combine data from two heterogenous sources and store them in a data warehouse for decision-making purposes.

## Project Structure
/data folder contains the northwind 2012.accdb and scriptNorthwind.sql and excel tables files containing the data from the Access DB.
/scripts folder contains:
    - 4 Python scripts (.py): etl_main.py DAHBOARD2.py connect.py crate_database.py DatabaseConfig.py
    
/reports folder contains a PDF file describing the entire process of creating the project.
/video folder contains a video explaining the creation of the project.

## Prerequisites
- Python 
- SQL Server
- Python Libraries:
   - pandas
   - pyodbc
   - streamlit
   - plotly
   - seaborn
   - sqlalchemy
   - openpyxl
   - xlrd
   - matplotlib
   - numpy
  
Command to install the required libraries: pip install pandas pyodbc streamlit plotly

## How to run the project

### 1. Create the Data Warehouse
Open the scripts/connect.py and run it
Next run scripts/create_database.py

### 2. Extract, Transform and Load the data
Execute this line in CMD: py scripts/etl_main.py 

### 3. Visualize the results
Execute this line in CMD: py -m streamlit run scripts/DAHBOARD2.py

## Author 
CHABANE Rym.
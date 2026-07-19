from flask import Flask, render_template, request
import pandas as pd
import numpy as np

app = Flask(__name__)

# 1. Load datasets
med_df = pd.read_csv('Extensive_A_Z_medicines_dataset_of_India.csv')
supp_df = pd.read_csv('Health_Suppliments_Flipkart_02_04_2022.csv')

# 2. Clean and Rename Supplements
supp_cleaned = supp_df.rename(columns={
    'title': 'name',
    'selling_price': 'price(₹)',
    'brand': 'manufacturer_name',
    'category': 'short_composition1',
    'highlights': 'use0'
})
supp_cleaned['short_composition2'] = np.nan
supp_cleaned['Consolidated_Side_Effects'] = "General wellness/fitness supplement."

# 3. Combine datasets
columns_to_keep = ['name', 'price(₹)', 'manufacturer_name', 'short_composition1', 'short_composition2', 'use0', 'Consolidated_Side_Effects']
df = pd.concat([med_df[columns_to_keep], supp_cleaned[columns_to_keep]], ignore_index=True)
df['name_lower'] = df['name'].astype(str).str.lower()

@app.route('/', methods=['GET', 'POST'])
def index():
    results = None
    original_medicine = None
    
    if request.method == 'POST':
        search_query = request.form['medicine_name'].lower().strip()
        searched_med = df[df['name_lower'].str.contains(search_query, na=False)]
        
        if not searched_med.empty:
            med_data = searched_med.iloc[0]
            # Handle missing composition
            composition = str(med_data['short_composition1']) if pd.notna(med_data['short_composition1']) else "General"
            
            original_medicine = {
                'name': med_data['name'],
                'composition': f"{med_data['short_composition1']} {med_data['short_composition2'] if pd.notna(med_data['short_composition2']) else ''}",
                'price': med_data['price(₹)'],
                'uses': med_data['use0'],
                'side_effects': med_data['Consolidated_Side_Effects']
            }
            
            # 4. Multi-Stage Filtering Logic
            # Stage 1: Filter by composition AND relevance to search query
            alternatives = df[
                (df['short_composition1'].str.contains(composition, case=False, na=False)) & 
                (df['name'].str.contains(search_query, case=False, na=False)) & 
                (df['name'] != med_data['name'])
            ]
            
            # Stage 2: Fallback to broader match if specific match is empty
            if alternatives.empty:
                alternatives = df[
                    (df['short_composition1'].str.contains(composition, case=False, na=False)) & 
                    (df['name'] != med_data['name'])
                ]
            
            # Sort and return
            alternatives = alternatives.sort_values(by='price(₹)').head(5)
            results = alternatives.to_dict('records')
        else:
            results = "Not Found"

    return render_template('index.html', results=results, original=original_medicine)

if __name__ == '__main__':
    app.run(debug=True)
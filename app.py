import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
import io

st.set_page_config(page_title="ERP Purchase Dashboard", layout="wide")

st.title("📈 Dashboard Analisi e Previsione Acquisti ERP")
st.markdown('''
Questa applicazione simula l'estrazione di dati storici di acquisto da un database ERP, 
calcola i principali KPI di acquisto e magazzino, mostra grafici interattivi e proietta le spese per i prossimi 24 mesi.
''')

# --- GENERAZIONE DATI (LOGICA ERP) ---
@st.cache_data
def genera_dati_erp():
    np.random.seed(42)
    fornitori = ['Rossi S.r.l.', 'Bianchi & Co.', 'Verdi Industriale', 'Forniture Alpha', 'Beta Technology']
    articoli = {
        'ART001': ('Cavo Rame 10m', 15.50, 'Elettrico'),
        'ART002': ('Interruttore Industriale', 45.00, 'Elettrico'),
        'ART003': ('Bullone M8 (Conf. 100)', 8.20, 'Ferramenta'),
        'ART004': ('Guarnizione Tubo 2"', 3.40, 'Idraulica'),
        'ART005': ('Valvola di Sicurezza', 120.00, 'Idraulica'),
        'ART006': ('Pannello Isolante', 25.90, 'Edilizia')
    }

    n_righe = 1200
    data_inizio = datetime(2023, 1, 1)
    dati_erp = []
    
    for i in range(n_righe):
        id_ordine = f"ODV-2023-{1000 + i}"
        data_ordine = data_inizio + timedelta(days=int(np.random.randint(0, 365)))
        giorni_previsti = int(np.random.randint(3, 8))
        data_consegna_prevista = data_ordine + timedelta(days=giorni_previsti)

        consegnato = np.random.choice([True, False], p=[0.95, 0.05])
        if consegnato:
            variazione_giorni = int(np.random.randint(-2, 6))
            data_consegna_effettiva = data_consegna_prevista + timedelta(days=variazione_giorni)
        else:
            data_consegna_effettiva = None

        fornitore = np.random.choice(fornitori)
        cod_articolo = np.random.choice(list(articoli.keys()))
        descrizione, prezzo_unitario, categoria = articoli[cod_articolo]
        quantita = int(np.random.randint(5, 100))
        prezzo_totale = round(quantita * prezzo_unitario, 2)

        if consegnato:
            fatturato = np.random.choice(['Sì', 'No'], p=[0.90, 0.10])
        else:
            fatturato = 'No'

        dati_erp.append({
            'ID_Ordine': id_ordine,
            'Data_Ordine': data_ordine,
            'Data_Prevista_Consegna': data_consegna_prevista,
            'Data_Effettiva_Consegna': data_consegna_effettiva,
            'Fornitore': fornitore,
            'Codice_Articolo': cod_articolo,
            'Descrizione': descrizione,
            'Categoria': categoria,
            'Quantita_Acquistata': quantita,
            'Prezzo_Unitario': prezzo_unitario,
            'Prezzo_Totale': prezzo_totale,
            'Fatturato': fatturato
        })

    df = pd.DataFrame(dati_erp)
    df = df.sort_values(by='Data_Ordine').reset_index(drop=True)
    
    # Calcolo importo fatturato
    df['Importo_Fatturato'] = df.apply(
        lambda row: row['Prezzo_Totale'] if row['Fatturato'] == 'Sì' else 0.0, axis=1
    )
    
    # Calcolo quantità non venduta
    def calcola_invenduto(row):
        if row['Fatturato'] == 'No':
            return row['Quantita_Acquistata']
        else:
            percentuale_invenduta = np.random.uniform(0.0, 0.15)
            return int(np.round(row['Quantita_Acquistata'] * percentuale_invenduta))
            
    df['Quantita_Non_Venduta'] = df.apply(calcola_invenduto, axis=1)
    df['Valore_Invenduto'] = df['Quantita_Non_Venduta'] * df['Prezzo_Unitario']
    
    return df

df_acquisti = genera_dati_erp()

# --- CALCOLO KPI ---
totale_spesa = df_acquisti['Prezzo_Totale'].sum()
totale_fatturato = df_acquisti['Importo_Fatturato'].sum()
totale_valore_invenduto = df_acquisti['Valore_Invenduto'].sum()
totale_pezzi_invenduti = df_acquisti['Quantita_Non_Venduta'].sum()
tasso_invenduto_valore = (totale_valore_invenduto / totale_spesa) * 100

ordini_totali = len(df_acquisti)
ordini_consegnati = df_acquisti['Data_Effettiva_Consegna'].notna().sum()
tasso_consegna = (ordini_consegnati / ordini_totali) * 100

ordini_evasi = df_acquisti[df_acquisti['Data_Effettiva_Consegna'].notna()].copy()
giorni_ritardo = (ordini_evasi['Data_Effettiva_Consegna'] - ordini_evasi['Data_Prevista_Consegna']).dt.days
ritardo_medio = giorni_ritardo.mean()

# --- SIDEBAR ---
st.sidebar.header("Filtri Dashboard")
fornitore_selezionato = st.sidebar.multiselect("Filtra per Fornitore", options=df_acquisti['Fornitore'].unique(), default=df_acquisti['Fornitore'].unique())
categoria_selezionata = st.sidebar.multiselect("Filtra per Categoria", options=df_acquisti['Categoria'].unique(), default=df_acquisti['Categoria'].unique())

df_filtrato = df_acquisti[
    (df_acquisti['Fornitore'].isin(fornitore_selezionato)) &
    (df_acquisti['Categoria'].isin(categoria_selezionata))
]

# --- SEZIONE KPI VISIVI ---
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric(label="Spesa Totale Ordinata", value=f"€ {df_filtrato['Prezzo_Totale'].sum():,.2f}")
with col2:
    st.metric(label="Importo Fatturato", value=f"€ {df_filtrato['Importo_Fatturato'].sum():,.2f}")
with col3:
    st.metric(label="Tasso di Consegna", value=f"{ (df_filtrato['Data_Effettiva_Consegna'].notna().sum() / len(df_filtrato) * 100):.2f}%")
with col4:
    st.metric(label="Ritardo Medio Consegna", value=f"{ ( (df_filtrato[df_filtrato['Data_Effettiva_Consegna'].notna()]['Data_Effettiva_Consegna'] - df_filtrato[df_filtrato['Data_Effettiva_Consegna'].notna()]['Data_Prevista_Consegna']).dt.days.mean() ):.1f} gg")

# --- GRAFICI PRINCIPALI ---
st.subheader("Analisi Distribuzione e Consegne")
fig, axes = plt.subplots(1, 3, figsize=(18, 5))
sns.set_theme(style="whitegrid")

# 1. Spesa vs Fatturato
importo_non_fatturato_f = df_filtrato['Prezzo_Totale'].sum() - df_filtrato['Importo_Fatturato'].sum()
axes[0].pie([df_filtrato['Importo_Fatturato'].sum(), importo_non_fatturato_f], 
           labels=['Fatturato', 'Non Fatturato'], autopct='%1.1f%%', startangle=140, colors=['#4CAF50', '#FF9800'])
axes[0].set_title('Suddivisione della Spesa', fontsize=12, fontweight='bold')

# 2. Consegne
consegnati_f = df_filtrato['Data_Effettiva_Consegna'].notna().sum()
non_consegnati_f = len(df_filtrato) - consegnati_f
sns.barplot(x=['Consegnati', 'Non Consegnati'], y=[consegnati_f, non_consegnati_f], ax=axes[1], palette=['#2196F3', '#F44336'], hue=['Consegnati', 'Non Consegnati'], legend=False)
axes[1].set_title('Stato Consegna Ordini', fontsize=12, fontweight='bold')

# 3. Ritardo
giorni_ritardo_f = (df_filtrato[df_filtrato['Data_Effettiva_Consegna'].notna()]['Data_Effettiva_Consegna'] - df_filtrato[df_filtrato['Data_Effettiva_Consegna'].notna()]['Data_Prevista_Consegna']).dt.days
sns.histplot(giorni_ritardo_f, bins=range(-3, 8), kde=True, ax=axes[2], color='#9C27B0')
axes[2].set_title('Distribuzione Giorni di Scostamento', fontsize=12, fontweight='bold')

st.pyplot(fig)

# --- ANDAMENTO MENSILE E PREVISIONI ---
st.subheader("Andamento Storico e Previsioni a 2 Anni (2024-2025)")

df_acquisti['Mese'] = df_acquisti['Data_Ordine'].dt.to_period('M')
andamento_mensile = df_acquisti.groupby('Mese').agg(
    Spesa_Totale=('Prezzo_Totale', 'sum'),
    Importo_Fatturato=('Importo_Fatturato', 'sum')
).reset_index()
andamento_mensile['Mese'] = andamento_mensile['Mese'].astype(str)

# Logica Previsioni
storico = andamento_mensile.copy()
mesi_futuri = 24
tasso_crescita_annua = 0.05
ultime_date = pd.date_range(start="2024-01-01", periods=mesi_futuri, freq='MS')
future_months = [d.strftime('%Y-%m') for d in ultime_date]

previsioni_spesa = []
previsioni_fatturato = []
for i in range(mesi_futuri):
    mese_corrispondente = i % 12
    val_spesa_2023 = storico.loc[mese_corrispondente, 'Spesa_Totale']
    val_fatturato_2023 = storico.loc[mese_corrispondente, 'Importo_Fatturato']
    anno_offset = (i // 12) + 1
    moltiplicatore_crescita = (1 + tasso_crescita_annua) ** anno_offset
    previsioni_spesa.append(max(0, val_spesa_2023 * moltiplicatore_crescita + np.random.normal(0, val_spesa_2023 * 0.02)))
    previsioni_fatturato.append(max(0, val_fatturato_2023 * moltiplicatore_crescita + np.random.normal(0, val_fatturato_2023 * 0.02)))

df_previsioni = pd.DataFrame({
    'Mese': future_months,
    'Spesa_Totale': previsioni_spesa,
    'Importo_Fatturato': previsioni_fatturato
})

storico_display = storico[['Mese', 'Spesa_Totale', 'Importo_Fatturato']].copy()
storico_display['Tipo'] = 'Storico'
df_previsioni['Tipo'] = 'Previsione'
df_totale = pd.concat([storico_display, df_previsioni]).reset_index(drop=True)

# Grafico di previsione
fig_prev, ax_prev = plt.subplots(figsize=(14, 6))
ax_prev.plot(df_totale[df_totale['Tipo']=='Storico']['Mese'], df_totale[df_totale['Tipo']=='Storico']['Spesa_Totale'], color='#FF9800', marker='o', label='Spesa Ordinata (Storico)')
ax_prev.plot(df_totale[df_totale['Tipo']=='Storico']['Mese'], df_totale[df_totale['Tipo']=='Storico']['Importo_Fatturato'], color='#4CAF50', marker='o', label='Importo Fatturato (Storico)')
ax_prev.plot(df_totale[df_totale['Tipo']=='Previsione']['Mese'], df_totale[df_totale['Tipo']=='Previsione']['Spesa_Totale'], color='#FFB74D', marker='x', linestyle='--', label='Spesa (Previsione)')
ax_prev.plot(df_totale[df_totale['Tipo']=='Previsione']['Mese'], df_totale[df_totale['Tipo']=='Previsione']['Importo_Fatturato'], color='#81C784', marker='x', linestyle='--', label='Fatturato (Previsione)')
ax_prev.axvline(x=11, color='grey', linestyle=':', label='Inizio Previsione')
plt.xticks(rotation=45)
ax_prev.legend()
st.pyplot(fig_prev)

# --- EXPORT DATI ---
st.subheader("Scarica i dati esportati")
buffer = io.BytesIO()
with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
    df_export_storico = df_acquisti.copy()
    df_export_storico['Mese'] = df_export_storico['Mese'].astype(str)
    df_export_storico.to_excel(writer, sheet_name='Dettaglio_Acquisti_2023', index=False)
    df_totale.to_excel(writer, sheet_name='Previsioni_Mensili_2024_2025', index=False)

st.download_button(
    label="Download Report Pianificazione Excel",
    data=buffer.getvalue(),
    file_name="Pianificazione_Acquisti_ERP_Previsioni.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)

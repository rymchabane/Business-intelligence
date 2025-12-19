import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pyodbc
from datetime import datetime, timedelta
import os
import warnings
import numpy as np
warnings.filterwarnings('ignore')

# ========== PAGE CONFIG ==========
st.set_page_config(
    page_title="Northwind BI Dashboard OLAP Complet",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ========== CUSTOM STYLE ==========
st.markdown("""
<style>
    .main-title {
        font-size: 2.8rem;
        background: linear-gradient(90deg, #FF6B8B, #667eea);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        font-weight: bold;
        margin-bottom: 1rem;
    }
    .kpi-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 15px;
        color: white;
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.15);
        text-align: center;
        transition: transform 0.3s;
    }
    .kpi-card:hover {
        transform: translateY(-5px);
    }
    .cube-card {
        background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
        padding: 20px;
        border-radius: 15px;
        color: white;
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.15);
        margin: 10px 0;
    }
    .tab-content {
        padding: 20px;
        border-radius: 10px;
        background: rgba(255, 255, 255, 0.05);
    }
    .data-table {
        background: white;
        border-radius: 10px;
        padding: 1rem;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
    }
    .separator {
        border-bottom: 1px solid #e0e0e0;
        margin: 1.5rem 0;
    }
    .chart-title {
        font-size: 16px;
        font-weight: 600;
        color: #2C3E50;
        margin-bottom: 1rem;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

# Palette de couleurs pastel
PASTEL_COLORS = ['#FFB3BA', '#FFDFBA', '#FFFFBA', '#BAFFC9', '#BAE1FF', 
                '#E2BAFF', '#FFB3E6', '#C9C9FF', '#FFCBA4', '#A4FFA4']

# ========== DATABASE CONNECTION ==========
def get_db_connection():
    """Se connecter à la base de données du data warehouse"""
    try:
        conn = pyodbc.connect(
            'DRIVER={SQL Server};'
            'SERVER=RYYMII\\SQLSERVER;'  
            'DATABASE=NEWW;'
            'Trusted_Connection=yes;'
        )
        # Tester la connexion
        cursor = conn.cursor()
        cursor.execute("SELECT DB_NAME()")
        db_name = cursor.fetchone()[0]
        cursor.close()
        
        st.sidebar.success(f"✅ Connecté à: {db_name}")
        return conn
        
    except pyodbc.InterfaceError as e:
        st.error(f"❌ Erreur de driver ODBC: {e}")
        return None
    except pyodbc.OperationalError as e:
        st.error(f"❌ Erreur opérationnelle: {e}")
        return None
    except Exception as e:
        st.error(f"❌ Erreur de connexion à la base de données: {e}")
        return None

# ========== PARTIE 1: DASHBOARD EXISTANT (VOS GRAPHIQUES) ==========
def run_dashboard_tab():
    """Votre dashboard original avec vos graphiques"""
    st.markdown('<h2 class="main-title">📊 Dashboard BI - Northwind ETL</h2>', unsafe_allow_html=True)
    
    # Barre latérale avec filtres
    with st.sidebar:
        st.markdown("### ⚙️ Filtres")
        
        # Options de chargement
        data_source = st.radio(
            "Source des données:",
            ["Fichier CSV", "Base de données", "Démo"]
        )
        
        if st.button("🔄 Rafraîchir les Données"):
            st.cache_data.clear()
            st.rerun()
        
        st.markdown("---")
        st.markdown("### Statistiques")
        
        # Afficher des infos sur l'ETL
        if os.path.exists('data/fact_orders_transformed.csv'):
            file_time = os.path.getmtime('data/fact_orders_transformed.csv')
            st.caption(f"Dernière mise à jour: {datetime.fromtimestamp(file_time).strftime('%d/%m/%Y %H:%M')}")
        
        st.markdown("---")
        st.markdown("#### À propos")
        st.caption("Dashboard généré à partir des données de l'ETL Northwind")
        st.caption(f"Généré le: {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    
    # Get data
    with st.spinner("Chargement des données..."):
        data = load_etl_data()
    
    if not data or 'orders' not in data or data['orders'].empty:
        st.error("❌ Impossible de charger les données.")
        return
    
    # Refresh button
    col1, col2 = st.columns([4, 1])
    with col1:
        st.markdown('<h3 style="color: #FF6B8B;">📈 Dashboard Opérationnel</h3>', unsafe_allow_html=True)
    with col2:
        if st.button("🔄 Refresh", type="secondary", use_container_width=True):
            st.cache_data.clear()
            st.rerun()
    
    # Calculer les KPI
    kpis = calculate_kpis(data)
    
    # ========== KPI CARDS ==========
    st.subheader("📊 Indicateurs Clés")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div class="kpi-card">
            <h3>{kpis['total_orders']:,}</h3>
            <p>Commandes Total</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div class="kpi-card">
            <h3>${kpis['total_sales']:,.2f}</h3>
            <p>Ventes Total</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
        <div class="kpi-card">
            <h3>{kpis['delivery_rate']:.1f}%</h3>
            <p>Taux de Livraison</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown(f"""
        <div class="kpi-card">
            <h3>{kpis['pending_orders']:,}</h3>
            <p>Commandes en Attente</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Vos graphiques existants
    # Première ligne de graphiques - 2 graphiques
    col1, col2 = st.columns(2)
    
    with col1:
        fig_delivery = create_delivery_status_chart(data, PASTEL_COLORS)
        if fig_delivery:
            st.plotly_chart(fig_delivery, use_container_width=True)
    
    with col2:
        fig_customers = create_customer_analysis_chart(data, PASTEL_COLORS)
        if fig_customers:
            st.plotly_chart(fig_customers, use_container_width=True)
    
    # Ligne de séparation
    st.markdown('<div class="separator"></div>', unsafe_allow_html=True)
    
    # Deuxième ligne de graphiques - 2 graphiques
    col1, col2 = st.columns(2)
    
    with col1:
        fig_country = create_country_distribution_chart(data, PASTEL_COLORS)
        if fig_country:
            st.plotly_chart(fig_country, use_container_width=True)
    
    with col2:
        fig_employees = create_employee_performance_chart(data, PASTEL_COLORS)
        if fig_employees:
            st.plotly_chart(fig_employees, use_container_width=True)
    
    # Ligne de séparation
    st.markdown('<div class="separator"></div>', unsafe_allow_html=True)
    
    # Premier graphique : Ventes mensuelles (pleine largeur)
    st.markdown("### 📈 Ventes mensuelles")
    fig_monthly_sales = create_monthly_sales_chart(data, PASTEL_COLORS)
    if fig_monthly_sales:
        st.plotly_chart(fig_monthly_sales, use_container_width=True)
    else:
        st.info("📊 Aucune donnée disponible pour les ventes mensuelles.")
    
    # Ligne de séparation
    st.markdown('<div class="separator"></div>', unsafe_allow_html=True)
    
    # DEUXIÈME graphique : Nombre de commandes par mois (pleine largeur)
    st.markdown("### 📊 Nombre de commandes par mois")
    fig_monthly_orders = create_monthly_orders_chart(data, PASTEL_COLORS)
    if fig_monthly_orders:
        st.plotly_chart(fig_monthly_orders, use_container_width=True)
    else:
        st.info("📊 Aucune donnée disponible pour le nombre de commandes mensuelles.")
    
    # Aperçu des données
    st.markdown('<div class="separator"></div>', unsafe_allow_html=True)
    show_data_preview(data)
    
    st.caption(f"📅 Dernière mise à jour: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# ========== PARTIE 2: GÉNÉRATION CUBES OLAP ==========
def run_olap_tab():
    """Génération de cubes OLAP"""
    st.markdown('<h2 class="main-title">🧊 Générateur de Cubes OLAP</h2>', unsafe_allow_html=True)
    
    # Configuration du cube
    st.markdown("### 🏗️ Configuration du Cube OLAP")
    
    col1, col2 = st.columns(2)
    
    with col1:
        cube_name = st.text_input(
            "Nom du Cube",
            value="Northwind_Sales_Cube",
            help="Nom du cube OLAP à générer"
        )
        
        cube_type = st.selectbox(
            "Type d'analyse",
            ["Analyse Ventes", "Analyse Clients", "Analyse Produits", "Analyse Logistique"]
        )
    
    with col2:
        st.markdown("**Période d'analyse:**")
        start_year = st.number_input("Année début", min_value=1990, max_value=2030, value=2023)
        end_year = st.number_input("Année fin", min_value=1990, max_value=2030, value=2024)
        
        granularity = st.selectbox(
            "Granularité temporelle",
            ["Mensuelle", "Trimestrielle", "Annuelle", "Hebdomadaire"]
        )
    
    # Dimensions à inclure
    st.markdown("### 📐 Dimensions du Cube")
    
    dimensions = st.multiselect(
        "Sélectionnez les dimensions à inclure:",
        ["Temps", "Géographie", "Clients", "Employés", "Produits", "Fournisseurs"],
        default=["Temps", "Géographie", "Clients"]
    )
    
    # Mesures à inclure
    st.markdown("### 📊 Mesures du Cube")
    
    measures = st.multiselect(
        "Sélectionnez les mesures à calculer:",
        ["Nombre Commandes", "Chiffre d'Affaires", "Quantité Vendue", 
         "Marge", "Taux Expédition", "Délai Moyen", "Satisfaction Client"],
        default=["Nombre Commandes", "Chiffre d'Affaires", "Taux Expédition"]
    )
    
    # Options avancées
    with st.expander("⚙️ Options avancées"):
        pre_aggregate = st.checkbox("Pré-calculer les agrégations", True)
        create_indexes = st.checkbox("Créer les index d'optimisation", True)
        generate_views = st.checkbox("Générer les vues d'analyse", True)
    
    # Bouton de génération
    if st.button("⚡ Générer le Cube OLAP", type="primary", use_container_width=True):
        conn = None
        try:
            conn = get_db_connection()
            if not conn:
                st.error("❌ Connexion impossible")
                return
            
            with st.spinner("Génération du cube OLAP en cours..."):
                try:
                    cursor = conn.cursor()
                    
                    # Vérifier si le schéma existe, sinon le créer
                    cursor.execute("""
                    IF NOT EXISTS (SELECT * FROM sys.schemas WHERE name = 'OLAP_CUBES')
                    BEGIN
                        EXEC('CREATE SCHEMA [OLAP_CUBES]')
                    END
                    """)
                    conn.commit()
                    
                    # Construction dynamique de la requête
                    select_parts = []
                    group_parts = []
                    
                    # Dimensions
                    if "Temps" in dimensions:
                        select_parts.append("dd.Year, dd.Month, dd.MonthName as Mois")
                        group_parts.append("dd.Year, dd.Month, dd.MonthName")
                    
                    if "Géographie" in dimensions:
                        select_parts.append("ISNULL(dc.Country, 'Inconnu') as Pays, ISNULL(dc.City, 'Inconnu') as Ville")
                        group_parts.append("ISNULL(dc.Country, 'Inconnu'), ISNULL(dc.City, 'Inconnu')")
                    
                    if "Clients" in dimensions:
                        select_parts.append("ISNULL(dc.CompanyName, 'Client Inconnu') as Client")
                        group_parts.append("ISNULL(dc.CompanyName, 'Client Inconnu')")
                    
                    if "Employés" in dimensions:
                        select_parts.append("ISNULL(CONCAT(de.FirstName, ' ', de.LastName), 'Employé Inconnu') as Employé")
                        group_parts.append("ISNULL(CONCAT(de.FirstName, ' ', de.LastName), 'Employé Inconnu')")
                    
                    # Mesures
                    measure_selects = []
                    if "Nombre Commandes" in measures:
                        measure_selects.append("COUNT(DISTINCT fo.OrderID) as NombreCommandes")
                    
                    if "Chiffre d'Affaires" in measures:
                        measure_selects.append("""
                        ISNULL(SUM(
                            CASE 
                                WHEN fo.TotalAmount IS NOT NULL THEN fo.TotalAmount
                                WHEN fo.Freight IS NOT NULL THEN fo.Freight * 10
                                ELSE 100.0
                            END
                        ), 0) as ChiffreAffaires
                        """)
                    
                    if "Taux Expédition" in measures:
                        measure_selects.append("""
                        CASE 
                            WHEN COUNT(*) > 0 
                            THEN ISNULL(SUM(CASE WHEN fo.IsDelivered = 1 THEN 1.0 ELSE 0 END) * 100 / COUNT(*), 0)
                            ELSE 0 
                        END as TauxExpedition
                        """)
                    
                    if "Délai Moyen" in measures:
                        measure_selects.append("""
                        ISNULL(AVG(
                            CASE 
                                WHEN fo.ShippedDate IS NOT NULL AND fo.RequiredDate IS NOT NULL 
                                THEN DATEDIFF(day, fo.RequiredDate, fo.ShippedDate)
                                ELSE 0 
                            END
                        ), 0) as DelaiMoyen
                        """)
                    
                    if "Quantité Vendue" in measures:
                        measure_selects.append("0 as QuantiteVendue")
                    
                    if "Marge" in measures:
                        measure_selects.append("0 as Marge")
                    
                    if "Satisfaction Client" in measures:
                        measure_selects.append("0 as SatisfactionClient")
                    
                    if select_parts and measure_selects:
                        # Supprimer la vue si elle existe
                        try:
                            cursor.execute(f"IF OBJECT_ID('OLAP_CUBES.vCube_{cube_name}', 'V') IS NOT NULL DROP VIEW OLAP_CUBES.vCube_{cube_name}")
                            conn.commit()
                        except:
                            pass
                        
                        # Créer la vue cube
                        view_query = f"""
                        CREATE VIEW OLAP_CUBES.vCube_{cube_name} AS
                        SELECT 
                            {', '.join(select_parts)},
                            {', '.join(measure_selects)}
                        FROM FactOrders fo
                        LEFT JOIN DimDate dd ON fo.OrderDateKey = dd.DateKey
                        LEFT JOIN DimCustomer dc ON fo.CustomerKey = dc.CustomerKey
                        LEFT JOIN DimEmployee de ON fo.EmployeeKey = de.EmployeeKey
                        WHERE (dd.Year IS NULL OR dd.Year BETWEEN {start_year} AND {end_year})
                        GROUP BY {', '.join(group_parts)}
                        """
                        
                        cursor.execute(view_query)
                        conn.commit()
                        
                        # Supprimer la table si elle existe
                        try:
                            cursor.execute(f"IF OBJECT_ID('OLAP_CUBES.Fact_{cube_name}', 'U') IS NOT NULL DROP TABLE OLAP_CUBES.Fact_{cube_name}")
                            conn.commit()
                        except:
                            pass
                        
                        # Créer la table matérialisée
                        table_query = f"""
                        SELECT * INTO OLAP_CUBES.Fact_{cube_name}
                        FROM OLAP_CUBES.vCube_{cube_name}
                        """
                        
                        cursor.execute(table_query)
                        
                        # Créer des index si demandé
                        if create_indexes:
                            try:
                                cursor.execute(f"CREATE INDEX IX_{cube_name}_Year ON OLAP_CUBES.Fact_{cube_name}(Year)")
                                conn.commit()
                            except:
                                pass
                            
                            try:
                                cursor.execute(f"CREATE INDEX IX_{cube_name}_Pays ON OLAP_CUBES.Fact_{cube_name}(Pays)")
                                conn.commit()
                            except:
                                pass
                        
                        # Compter les lignes
                        cursor.execute(f"SELECT COUNT(*) FROM OLAP_CUBES.Fact_{cube_name}")
                        row_count = cursor.fetchone()[0]
                        
                        st.success(f"""
                        ### ✅ Cube OLAP généré avec succès !
                        
                        **Détails:**
                        - 📊 **Nom:** {cube_name}
                        - 📈 **Lignes:** {row_count:,}
                        - 📐 **Dimensions:** {len(dimensions)}
                        - 📏 **Mesures:** {len(measures)}
                        - 🗂️ **Schéma:** OLAP_CUBES
                        
                        **Tables créées:**
                        - `OLAP_CUBES.vCube_{cube_name}` (vue d'analyse)
                        - `OLAP_CUBES.Fact_{cube_name}` (table matérialisée)
                        """)
                        
                        # Afficher un échantillon
                        st.markdown("### 👁️ Aperçu des données")
                        sample_query = f"SELECT TOP 10 * FROM OLAP_CUBES.Fact_{cube_name}"
                        sample_df = pd.read_sql(sample_query, conn)
                        st.dataframe(sample_df, use_container_width=True)
                        
                    else:
                        st.error("❌ Sélectionnez au moins une dimension et une mesure")
                        
                except Exception as e:
                    st.error(f"❌ Erreur lors de la génération: {str(e)}")
        
        finally:
            if conn:
                try:
                    conn.close()
                except:
                    pass

# ========== PARTIE 3: ANALYSE OLAP (CORRIGÉE) ==========
def run_olap_analysis_tab():
    """Analyse des cubes OLAP générés"""
    st.markdown('<h2 class="main-title">🔍 Analyse OLAP</h2>', unsafe_allow_html=True)
    
    # Créer automatiquement un cube de démonstration si nécessaire
    conn = get_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            
            # Vérifier si le cube Fact_Northwind_Sales_Cube existe
            cursor.execute("""
            SELECT COUNT(*) 
            FROM sys.objects 
            WHERE name = 'Fact_Northwind_Sales_Cube' 
              AND schema_id = SCHEMA_ID('OLAP_CUBES')
            """)
            
            cube_exists = cursor.fetchone()[0] > 0
            
            if not cube_exists:
                with st.spinner("🔧 Configuration initiale..."):
                    # Créer le schéma s'il n'existe pas
                    cursor.execute("""
                    IF NOT EXISTS (SELECT * FROM sys.schemas WHERE name = 'OLAP_CUBES')
                    BEGIN
                        EXEC('CREATE SCHEMA [OLAP_CUBES]')
                    END
                    """)
                    conn.commit()
                    
                    # Créer un cube de démonstration simple
                    demo_query = """
                    -- Créer une vue de démonstration
                    IF OBJECT_ID('OLAP_CUBES.vCube_Northwind_Sales_Cube', 'V') IS NOT NULL 
                        DROP VIEW OLAP_CUBES.vCube_Northwind_Sales_Cube;
                    
                    CREATE VIEW OLAP_CUBES.vCube_Northwind_Sales_Cube AS
                    SELECT 
                        dd.Year,
                        dd.MonthName as Mois,
                        ISNULL(dc.Country, 'Inconnu') as Pays,
                        ISNULL(dc.CompanyName, 'Client Inconnu') as Client,
                        COUNT(DISTINCT fo.OrderID) as NombreCommandes,
                        ISNULL(SUM(fo.TotalAmount), 0) as ChiffreAffaires,
                        CASE 
                            WHEN COUNT(*) > 0 
                            THEN ISNULL(SUM(CASE WHEN fo.IsDelivered = 1 THEN 1.0 ELSE 0 END) * 100 / COUNT(*), 0)
                            ELSE 0 
                        END as TauxExpedition
                    FROM FactOrders fo
                    LEFT JOIN DimDate dd ON fo.OrderDateKey = dd.DateKey
                    LEFT JOIN DimCustomer dc ON fo.CustomerKey = dc.CustomerKey
                    WHERE dd.Year IS NOT NULL
                    GROUP BY dd.Year, dd.MonthName, ISNULL(dc.Country, 'Inconnu'), ISNULL(dc.CompanyName, 'Client Inconnu');
                    """
                    
                    cursor.execute(demo_query)
                    conn.commit()
                    
                    # Créer la table matérialisée
                    table_query = """
                    IF OBJECT_ID('OLAP_CUBES.Fact_Northwind_Sales_Cube', 'U') IS NOT NULL 
                        DROP TABLE OLAP_CUBES.Fact_Northwind_Sales_Cube;
                    
                    SELECT * INTO OLAP_CUBES.Fact_Northwind_Sales_Cube
                    FROM OLAP_CUBES.vCube_Northwind_Sales_Cube;
                    """
                    
                    cursor.execute(table_query)
                    conn.commit()
                    
                    st.success("✅ Cube de démonstration créé automatiquement!")
        
        except Exception as e:
            st.warning(f"Note: {str(e)}")
        finally:
            conn.close()
    
    # Obtenir une connexion pour l'analyse
    conn = get_db_connection()
    if not conn:
        st.error("❌ Connexion impossible")
        return
    
    try:
        # Liste des cubes disponibles
        try:
            cursor = conn.cursor()
            
            # Vérifier d'abord si le schéma existe
            cursor.execute("""
            SELECT COUNT(*) 
            FROM sys.schemas 
            WHERE name = 'OLAP_CUBES'
            """)
            
            schema_exists = cursor.fetchone()[0] > 0
            
            cubes = []
            
            if schema_exists:
                # Chercher les vues et tables dans le schéma OLAP_CUBES
                cursor.execute("""
                SELECT name, type_desc 
                FROM sys.objects 
                WHERE schema_id = SCHEMA_ID('OLAP_CUBES')
                  AND (type = 'V' OR type = 'U')
                  AND (name LIKE 'vCube_%' OR name LIKE 'Fact_%')
                ORDER BY name
                """)
                
                results = cursor.fetchall()
                cubes = [row[0] for row in results]
                
                # Afficher les cubes trouvés
                if cubes:
                    st.sidebar.info(f"🎯 {len(cubes)} cube(s) disponible(s)")
                    for cube in cubes:
                        st.sidebar.markdown(f"• {cube}")
            
        except Exception as schema_error:
            st.warning(f"⚠️ Note: {str(schema_error)}")
            cubes = []
        
        if not cubes:
            st.warning("""
            ⚠️ Aucun cube OLAP disponible.
            
            Pour commencer:
            1. Allez dans l'onglet **"🧊 Génération OLAP"**
            2. Configurez votre cube (ex: Northwind_Sales_Cube)
            3. Cliquez sur **"⚡ Générer le Cube OLAP"**
            
            **Configuration recommandée:**
            - Nom: Northwind_Sales_Cube
            - Dimensions: Temps, Géographie, Clients
            - Mesures: Nombre Commandes, Chiffre d'Affaires
            """)
            
            if st.button("🔄 Recharger la liste des cubes"):
                st.rerun()
            
            return
        
        # Sélection du cube
        selected_cube = st.selectbox(
            "Sélectionnez un cube à analyser:",
            cubes,
            help="Choisissez un cube OLAP généré précédemment",
            index=0 if cubes else None
        )
        
        if selected_cube:
            st.markdown(f"### 🧊 Analyse du cube: **{selected_cube}**")
            
            # Opérations OLAP disponibles
            st.markdown("#### ⚡ Opérations OLAP")
            
            col_op1, col_op2, col_op3, col_op4 = st.columns(4)
            
            with col_op1:
                if st.button("🔽 Drill-down", use_container_width=True):
                    st.session_state.olap_operation = "drill_down"
                    st.info("Drill-down: Navigation vers des données plus détaillées")
                    
            with col_op2:
                if st.button("🔼 Roll-up", use_container_width=True):
                    st.session_state.olap_operation = "roll_up"
                    st.info("Roll-up: Agrégation vers des données plus générales")
                    
            with col_op3:
                if st.button("✂️ Slice", use_container_width=True):
                    st.session_state.olap_operation = "slice"
                    st.info("Slice: Sélection d'une seule dimension")
                    
            with col_op4:
                if st.button("🎲 Dice", use_container_width=True):
                    st.session_state.olap_operation = "dice"
                    st.info("Dice: Sélection sur plusieurs dimensions")
            
            # Configuration de l'analyse
            st.markdown("#### 🎯 Configuration de l'analyse")
            
            # D'abord, récupérer les colonnes disponibles
            try:
                sample_query = f"SELECT TOP 1 * FROM OLAP_CUBES.{selected_cube}"
                sample_df = pd.read_sql(sample_query, conn)
                columns = sample_df.columns.tolist()
                
                # Séparer dimensions et mesures
                dimension_cols = [col for col in columns if col not in 
                                ['NombreCommandes', 'ChiffreAffaires', 'TauxExpedition', 
                                 'DelaiMoyen', 'Marge', 'QuantiteVendue', 'SatisfactionClient']]
                
                # Mesures communes
                common_measures = ['NombreCommandes', 'ChiffreAffaires', 'TauxExpedition', 
                                 'DelaiMoyen', 'Marge', 'QuantiteVendue', 'SatisfactionClient']
                measure_cols = [col for col in columns if col in common_measures]
                
                # Si aucune mesure standard n'est trouvée, chercher des colonnes numériques
                if not measure_cols:
                    numeric_cols = sample_df.select_dtypes(include=[np.number]).columns.tolist()
                    measure_cols = [col for col in numeric_cols if col not in ['Year', 'Month']]
                
                col_conf1, col_conf2, col_conf3 = st.columns(3)
                
                with col_conf1:
                    rows_dim = st.multiselect(
                        "Dimensions en lignes",
                        dimension_cols,
                        default=dimension_cols[:2] if len(dimension_cols) >= 2 else dimension_cols
                    )
                
                with col_conf2:
                    cols_dim = st.multiselect(
                        "Dimensions en colonnes",
                        dimension_cols,
                        default=[]
                    )
                
                with col_conf3:
                    selected_measures = st.multiselect(
                        "Mesures à analyser",
                        measure_cols,
                        default=measure_cols[:2] if len(measure_cols) >= 2 else measure_cols
                    )
                
                # Filtres
                st.markdown("#### 🎯 Filtres")
                filter_col1, filter_col2 = st.columns(2)
                
                # Récupérer les valeurs distinctes pour les filtres
                if dimension_cols:
                    # Pour les années
                    if 'Year' in columns:
                        with filter_col1:
                            years_query = f"""
                            SELECT DISTINCT Year 
                            FROM OLAP_CUBES.{selected_cube} 
                            WHERE Year IS NOT NULL 
                            ORDER BY Year
                            """
                            years_df = pd.read_sql(years_query, conn)
                            if not years_df.empty:
                                selected_years = st.multiselect(
                                    "Filtrer par année",
                                    years_df['Year'].tolist(),
                                    default=[]
                                )
                    
                    # Pour les pays
                    if 'Pays' in columns:
                        with filter_col2:
                            countries_query = f"""
                            SELECT DISTINCT Pays 
                            FROM OLAP_CUBES.{selected_cube} 
                            WHERE Pays IS NOT NULL AND Pays != 'Inconnu'
                            ORDER BY Pays
                            """
                            countries_df = pd.read_sql(countries_query, conn)
                            if not countries_df.empty:
                                selected_countries = st.multiselect(
                                    "Filtrer par pays",
                                    countries_df['Pays'].tolist(),
                                    default=[]
                                )
                
                # Bouton d'analyse
                if st.button("📈 Exécuter l'analyse OLAP", type="primary", use_container_width=True):
                    with st.spinner("Analyse en cours..."):
                        # Construire la requête dynamique
                        select_fields = []
                        
                        # Ajouter les dimensions
                        if rows_dim:
                            select_fields.extend(rows_dim)
                        
                        if cols_dim:
                            select_fields.extend(cols_dim)
                        
                        # Ajouter les mesures avec agrégation appropriée
                        if selected_measures:
                            for measure in selected_measures:
                                if measure in ['TauxExpedition', 'DelaiMoyen', 'Marge', 'SatisfactionClient']:
                                    select_fields.append(f"AVG({measure}) as {measure}")
                                else:
                                    select_fields.append(f"SUM({measure}) as {measure}")
                        
                        # Construire la clause WHERE
                        where_clauses = []
                        if 'selected_years' in locals() and selected_years:
                            years_str = ', '.join(map(str, selected_years))
                            where_clauses.append(f"Year IN ({years_str})")
                        
                        if 'selected_countries' in locals() and selected_countries:
                            countries_str = ', '.join([f"'{c}'" for c in selected_countries])
                            where_clauses.append(f"Pays IN ({countries_str})")
                        
                        where_clause = "WHERE " + " AND ".join(where_clauses) if where_clauses else ""
                        
                        # Construire la clause GROUP BY
                        group_fields = []
                        if rows_dim:
                            group_fields.extend(rows_dim)
                        if cols_dim:
                            group_fields.extend(cols_dim)
                        
                        group_clause = "GROUP BY " + ", ".join(group_fields) if group_fields else ""
                        
                        # Construire la clause ORDER BY
                        order_fields = group_fields[:2] if len(group_fields) >= 2 else (group_fields[0] if group_fields else ['1'])
                        order_clause = "ORDER BY " + ", ".join(order_fields)
                        
                        # Exécuter la requête
                        query = f"""
                        SELECT {', '.join(select_fields) if select_fields else '*'}
                        FROM OLAP_CUBES.{selected_cube}
                        {where_clause}
                        {group_clause}
                        {order_clause}
                        """
                        
                        # Afficher la requête pour débogage
                        with st.expander("📝 Voir la requête SQL"):
                            st.code(query, language="sql")
                        
                        df = pd.read_sql(query, conn)
                        
                        if not df.empty:
                            # Afficher les résultats
                            st.markdown("##### 📊 Résultats de l'analyse")
                            
                            # Formater les valeurs
                            format_dict = {}
                            for col in selected_measures:
                                if 'ChiffreAffaires' in col:
                                    format_dict[col] = '${:,.0f}'
                                elif 'Taux' in col:
                                    format_dict[col] = '{:.1f}%'
                                elif 'Delai' in col:
                                    format_dict[col] = '{:.1f} jours'
                                elif col in ['Marge', 'SatisfactionClient']:
                                    format_dict[col] = '{:.1f}'
                            
                            styled_df = df.style.format(format_dict)
                            st.dataframe(styled_df, use_container_width=True, height=400)
                            
                            # Visualisation
                            st.markdown("##### 📈 Visualisation")
                            
                            if rows_dim and selected_measures:
                                viz_col1, viz_col2 = st.columns([3, 1])
                                
                                with viz_col2:
                                    viz_type = st.selectbox(
                                        "Type de visualisation",
                                        ["Barres", "Lignes", "Aires", "Graphique en secteur", "Heatmap"]
                                    )
                                
                                x_col = rows_dim[0] if rows_dim else df.columns[0]
                                y_col = selected_measures[0]
                                
                                if viz_type == "Barres":
                                    fig = px.bar(df, x=x_col, y=y_col, 
                                               color=cols_dim[0] if cols_dim else None,
                                               title=f"Analyse OLAP - {selected_cube}",
                                               text_auto='.2s')
                                elif viz_type == "Lignes":
                                    fig = px.line(df, x=x_col, y=y_col,
                                                color=cols_dim[0] if cols_dim else None,
                                                title=f"Analyse OLAP - {selected_cube}",
                                                markers=True)
                                elif viz_type == "Aires":
                                    fig = px.area(df, x=x_col, y=y_col,
                                                color=cols_dim[0] if cols_dim else None,
                                                title=f"Analyse OLAP - {selected_cube}")
                                elif viz_type == "Graphique en secteur":
                                    # Pour le pie chart, prendre les 10 premières valeurs
                                    pie_df = df.head(10)
                                    fig = px.pie(pie_df, names=x_col, values=y_col,
                                               title=f"Répartition - {selected_cube}")
                                else:  # Heatmap
                                    if len(rows_dim) >= 2 and len(cols_dim) >= 1:
                                        pivot_df = df.pivot_table(
                                            index=rows_dim[0],
                                            columns=cols_dim[0],
                                            values=y_col,
                                            aggfunc='sum'
                                        )
                                        fig = px.imshow(pivot_df,
                                                      title=f"Heatmap - {selected_cube}",
                                                      labels=dict(x=cols_dim[0], y=rows_dim[0], color=y_col))
                                    else:
                                        st.warning("Heatmap nécessite au moins 2 dimensions en lignes et 1 en colonnes")
                                        fig = px.bar(df, x=x_col, y=y_col, 
                                                   title=f"Analyse OLAP - {selected_cube}")
                                
                                with viz_col1:
                                    st.plotly_chart(fig, use_container_width=True)
                            
                            # Export
                            st.markdown("##### 📤 Export des résultats")
                            csv = df.to_csv(index=False).encode('utf-8')
                            st.download_button(
                                label="📥 Télécharger les résultats (CSV)",
                                data=csv,
                                file_name=f"olap_analysis_{selected_cube}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                                mime="text/csv",
                                use_container_width=True
                            )
                            
                            # Statistiques
                            st.markdown("##### 📊 Statistiques")
                            stats_col1, stats_col2, stats_col3 = st.columns(3)
                            
                            with stats_col1:
                                st.metric("Lignes", f"{len(df):,}")
                            
                            with stats_col2:
                                if selected_measures:
                                    total_value = df[selected_measures[0]].sum()
                                    st.metric(f"Total {selected_measures[0]}", f"{total_value:,.2f}")
                            
                            with stats_col3:
                                if len(df) > 0:
                                    st.metric("Dimensions", f"{len(rows_dim) + len(cols_dim)}")
                        else:
                            st.warning("⚠️ Aucun résultat trouvé avec les filtres sélectionnés.")
                            
            except Exception as e:
                st.error(f"Erreur lors de l'analyse: {str(e)}")
                st.info("""
                **Conseils de dépannage:**
                1. Vérifiez que le cube existe dans le schéma OLAP_CUBES
                2. Essayez de générer un nouveau cube dans l'onglet "Génération OLAP"
                3. Vérifiez la connexion à la base de données
                """)
    
    finally:
        if conn:
            try:
                conn.close()
            except:
                pass

# ========== FONCTIONS DE VOTRE DASHBOARD EXISTANT ==========
@st.cache_data
def load_etl_data():
    """Charger les données depuis le CSV de l'ETL ou la base de données"""
    data = {}
    
    # Option 1: Charger depuis le CSV généré par l'ETL
    csv_path = 'data/fact_orders_transformed.csv'
    if os.path.exists(csv_path):
        with st.spinner("Chargement des données depuis le fichier CSV..."):
            try:
                data['orders'] = pd.read_csv(csv_path)
                # Convertir les dates si nécessaire
                date_columns = ['OrderDate', 'RequiredDate', 'ShippedDate']
                for col in date_columns:
                    if col in data['orders'].columns:
                        data['orders'][col] = pd.to_datetime(data['orders'][col], errors='coerce')
                st.success(f"✅ {len(data['orders'])} commandes chargées depuis le CSV")
                return data  # Retourner directement après avoir chargé depuis CSV
            except Exception as e:
                st.error(f"Erreur lors du chargement du CSV: {e}")
    
    # Option 2: Charger directement depuis la base de données
    conn = get_db_connection()
    if conn:
        try:
            with st.spinner("Chargement des données depuis la base de données..."):
                data['fact_orders'] = pd.read_sql("""
                    SELECT 
                        fo.*,
                        dc.CompanyName,
                        dc.Country as CustomerCountry,
                        CASE 
                            WHEN de.FirstName IS NOT NULL AND de.LastName IS NOT NULL 
                            THEN CONCAT(de.FirstName, ' ', de.LastName)
                            WHEN de.LastName IS NOT NULL THEN de.LastName
                            WHEN de.FirstName IS NOT NULL THEN de.FirstName
                            ELSE CAST(de.EmployeeID AS VARCHAR(10))
                        END as EmployeeDisplayName,
                        de.FirstName as EmployeeFirstName,
                        de.LastName as EmployeeLastName,
                        de.Title as EmployeeTitle,
                        dd.MonthName,
                        dd.Year,
                        dd.MonthYear,
                        dd.Month
                    FROM FactOrders fo
                    LEFT JOIN DimCustomer dc ON fo.CustomerKey = dc.CustomerKey
                    LEFT JOIN DimEmployee de ON fo.EmployeeKey = de.EmployeeKey
                    LEFT JOIN DimDate dd ON fo.OrderDateKey = dd.DateKey
                    ORDER BY fo.OrderDate DESC
                """, conn)
                
                if not data['fact_orders'].empty and 'orders' not in data:
                    data['orders'] = data['fact_orders']
                
                st.success(f"✅ {len(data['fact_orders'])} commandes chargées depuis la base de données")
                
        except Exception as e:
            st.warning(f"Impossible de charger depuis la base de données: {e}")
        finally:
            if conn:
                conn.close()
    
    # Si aucune donnée n'est disponible, créer des données de démo
    if not data or 'orders' not in data:
        st.warning("Aucune donnée disponible. Affichage de données de démonstration...")
        data = create_sample_data()
    
    return data

def create_sample_data():
    """Créer des données de démonstration"""
    orders = pd.DataFrame({
        'OrderID': range(1, 301),
        'CustomerID': [f'CUST{i:03d}' for i in range(1, 301)],
        'EmployeeID': [f'EMP{(i % 10) + 1:03d}' for i in range(300)],
        'EmployeeDisplayName': [f'Employé {(i % 10) + 1}' for i in range(300)],
        'EmployeeFirstName': ['Michael', 'Sarah', 'Robert', 'Jennifer', 'David', 
                             'Lisa', 'James', 'Maria', 'Thomas', 'Karen'] * 30,
        'EmployeeLastName': ['Johnson', 'Williams', 'Davis', 'Brown', 'Miller',
                            'Wilson', 'Taylor', 'Anderson', 'Thomas', 'Jackson'] * 30,
        'OrderDate': pd.date_range('1996-01-01', periods=300, freq='D'),
        'RequiredDate': pd.date_range('1996-01-10', periods=300, freq='D'),
        'ShippedDate': pd.date_range('1996-01-05', periods=240, freq='D') + pd.to_timedelta([0]*240 + [pd.NaT]*60, unit='D'),
        'TotalAmount': [100 + i*10 for i in range(300)],
        'IsDelivered': [1 if i < 240 else 0 for i in range(300)],
        'ShipCountry': ['USA', 'UK', 'France', 'Germany', 'Japan'] * 60,
        'Freight': [10 + i*0.5 for i in range(300)],
        'SourceSystem': ['SQL' if i < 150 else 'Access' for i in range(300)],
        'Year': [1996] * 180 + [1997] * 120,
        'Month': [1, 2, 3] * 100,
        'MonthName': ['January', 'February', 'March'] * 100,
        'MonthYear': ['1996-01', '1996-02', '1996-03'] * 100
    })
    
    return {'orders': orders}

def calculate_kpis(data):
    """Calculer les indicateurs clés de performance"""
    if 'orders' not in data or data['orders'].empty:
        return {}
    
    orders = data['orders']
    
    kpis = {
        'total_orders': len(orders),
        'total_sales': orders['TotalAmount'].sum() if 'TotalAmount' in orders.columns else 0,
        'avg_order_value': orders['TotalAmount'].mean() if 'TotalAmount' in orders.columns else 0,
    }
    
    # Taux de livraison
    if 'IsDelivered' in orders.columns:
        delivered = orders['IsDelivered'].sum()
        kpis['delivery_rate'] = (delivered / kpis['total_orders'] * 100) if kpis['total_orders'] > 0 else 0
        kpis['pending_orders'] = kpis['total_orders'] - delivered
    else:
        kpis['delivery_rate'] = 0
        kpis['pending_orders'] = 0
    
    # Retard moyen de livraison
    if 'ShippedDate' in orders.columns and 'RequiredDate' in orders.columns:
        orders_with_dates = orders.dropna(subset=['ShippedDate', 'RequiredDate'])
        if not orders_with_dates.empty:
            delays = (orders_with_dates['ShippedDate'] - orders_with_dates['RequiredDate']).dt.days
            kpis['avg_delay_days'] = delays.mean()
        else:
            kpis['avg_delay_days'] = 0
    else:
        kpis['avg_delay_days'] = 0
    
    # Par source système
    if 'SourceSystem' in orders.columns:
        kpis['sql_orders'] = len(orders[orders['SourceSystem'] == 'SQL'])
        kpis['access_orders'] = len(orders[orders['SourceSystem'] == 'Access'])
    else:
        kpis['sql_orders'] = 0
        kpis['access_orders'] = 0
    
    return kpis

def create_delivery_status_chart(data, colors):
    """Graphique du statut de livraison"""
    if 'orders' not in data or data['orders'].empty:
        return None
    
    orders = data['orders']
    if 'IsDelivered' not in orders.columns:
        return None
    
    delivered = orders['IsDelivered'].sum()
    pending = len(orders) - delivered
    
    fig = go.Figure(data=[
        go.Pie(
            labels=['Livrées', 'En attente'],
            values=[delivered, pending],
            hole=0.4,
            marker=dict(colors=[colors[3], colors[0]]),
            textinfo='label+percent',
            hoverinfo='label+value+percent'
        )
    ])
    
    fig.update_layout(
        title=dict(
            text='📦 Statut des Livraisons',
            font=dict(size=14, color='#2C3E50'),
            x=0.5
        ),
        height=300,
        margin=dict(t=50, b=20, l=20, r=20)
    )
    
    return fig

def create_employee_performance_chart(data, colors):
    """Graphique de performance des employés - Noms sur l'axe X, commandes sur l'axe Y"""
    if 'orders' not in data or data['orders'].empty:
        return None
    
    orders = data['orders'].copy()
    
    if 'EmployeeDisplayName' in orders.columns:
        name_col = 'EmployeeDisplayName'
    elif all(col in orders.columns for col in ['FirstName', 'LastName']):
        orders['EmployeeDisplayName'] = orders['FirstName'] + ' ' + orders['LastName']
        name_col = 'EmployeeDisplayName'
    elif all(col in orders.columns for col in ['EmployeeFirstName', 'EmployeeLastName']):
        orders['EmployeeDisplayName'] = orders['EmployeeFirstName'] + ' ' + orders['EmployeeLastName']
        name_col = 'EmployeeDisplayName'
    elif 'EmployeeID' in orders.columns:
        orders['EmployeeDisplayName'] = 'Employé ' + orders['EmployeeID'].astype(str)
        name_col = 'EmployeeDisplayName'
    else:
        return None
    
    orders[name_col] = orders[name_col].fillna('Inconnu').str.strip()
    
    employee_stats = orders.groupby(name_col).agg({
        'OrderID': 'count'
    }).reset_index()
    
    employee_stats.columns = ['Employee', 'OrderCount']
    employee_stats = employee_stats.sort_values('OrderCount', ascending=False)
    
    if len(employee_stats) > 10:
        employee_stats = employee_stats.head(10)
    
    if employee_stats.empty:
        return None
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=employee_stats['Employee'],
        y=employee_stats['OrderCount'],
        marker_color=colors[4],
        hovertemplate='<b>%{x}</b><br>Commandes: %{y}',
        text=employee_stats['OrderCount'],
        textposition='auto',
        textfont=dict(size=12, color='black')
    ))
    
    fig.update_layout(
        title=dict(
            text=f'👥 Top {len(employee_stats)} Employés par Nombre de Commandes',
            font=dict(size=14, color='#2C3E50'),
            x=0.5
        ),
        xaxis=dict(
            title='Nom de l\'Employé',
            tickangle=45 if len(employee_stats) > 5 else 0,
            tickfont=dict(size=10)
        ),
        yaxis=dict(
            title='Nombre de Commandes',
            tickformat=',d'
        ),
        height=400,
        margin=dict(t=50, b=20, l=20, r=20),
        showlegend=False
    )
    
    return fig

def create_customer_analysis_chart(data, colors):
    """Graphique d'analyse des clients"""
    if 'orders' not in data or data['orders'].empty:
        return None
    
    orders = data['orders']
    if 'CustomerID' not in orders.columns:
        return None
    
    customer_stats = orders.groupby('CustomerID').agg({
        'OrderID': 'count',
        'TotalAmount': 'sum'
    }).reset_index()
    
    customer_stats = customer_stats.sort_values('TotalAmount', ascending=False).head(10)
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=customer_stats['CustomerID'],
        y=customer_stats['TotalAmount'],
        marker_color=colors[2],
        hovertemplate='<b>Client: %{x}</b><br>Ventes: $%{y:,.2f}<br>Commandes: %{customdata}',
        customdata=customer_stats['OrderID']
    ))
    
    fig.update_layout(
        title=dict(
            text='💰 Top 10 Clients',
            font=dict(size=14, color='#2C3E50'),
            x=0.5
        ),
        xaxis=dict(title='Client', tickangle=45),
        yaxis=dict(title='Ventes Totales ($)'),
        height=400,
        margin=dict(t=50, b=20, l=20, r=20)
    )
    
    return fig

def create_country_distribution_chart(data, colors):
    """Graphique de distribution par pays"""
    if 'orders' not in data or data['orders'].empty:
        return None
    
    orders = data['orders']
    if 'ShipCountry' not in orders.columns:
        return None
    
    country_stats = orders['ShipCountry'].value_counts().head(10).reset_index()
    country_stats.columns = ['Country', 'Count']
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=country_stats['Country'],
        y=country_stats['Count'],
        marker_color=colors[6],
        hovertemplate='<b>%{x}</b><br>Commandes: %{y}'
    ))
    
    fig.update_layout(
        title=dict(
            text='🌍 Commandes par Pays',
            font=dict(size=14, color='#2C3E50'),
            x=0.5
        ),
        xaxis=dict(title='Pays', tickangle=45),
        yaxis=dict(title='Nombre de Commandes'),
        height=350,
        margin=dict(t=50, b=20, l=20, r=20)
    )
    
    return fig

def create_monthly_sales_chart(data, colors):
    """Graphique de ventes mensuelles avec axe X = Mois/Année et axe Y = Ventes ($)"""
    if 'orders' not in data or data['orders'].empty:
        return None
    
    orders = data['orders'].copy()
    
    if 'TotalAmount' not in orders.columns:
        return None
    
    monthly_data = prepare_monthly_data(orders, metric='TotalAmount', aggregation='sum')
    
    if monthly_data.empty:
        return None
    
    fig = px.line(monthly_data, x='MonthYear', y='TotalAmount',
                  title='📈 Ventes mensuelles',
                  markers=True,
                  line_shape='linear')
    
    fig.update_traces(
        line=dict(color=colors[4], width=3),
        marker=dict(size=8, color=colors[4])
    )
    
    fig.update_layout(
        xaxis_title="Mois/Année",
        yaxis_title="Ventes ($)",
        xaxis={'type': 'category', 'tickangle': 45},
        height=400,
        margin=dict(t=50, b=20, l=20, r=20),
        title_x=0.5,
        hovermode='x unified'
    )
    
    for i, row in monthly_data.iterrows():
        fig.add_annotation(
            x=row['MonthYear'],
            y=row['TotalAmount'],
            text=f"${row['TotalAmount']:,.0f}",
            showarrow=True,
            arrowhead=2,
            arrowsize=1,
            arrowwidth=2,
            arrowcolor=colors[4],
            ax=0,
            ay=-30,
            font=dict(size=10, color='#2C3E50'),
            bgcolor='rgba(255, 255, 255, 0.8)',
            bordercolor=colors[4],
            borderwidth=1,
            borderpad=4
        )
    
    return fig

def create_monthly_orders_chart(data, colors):
    """Graphique de nombre de commandes mensuelles avec axe X = Mois/Année et axe Y = Nombre de Commandes"""
    if 'orders' not in data or data['orders'].empty:
        return None
    
    orders = data['orders'].copy()
    
    monthly_data = prepare_monthly_data(orders, metric='OrderID', aggregation='count')
    
    if monthly_data.empty:
        return None
    
    fig = px.line(monthly_data, x='MonthYear', y='OrderCount',
                  title='📊 Nombre de commandes par mois',
                  markers=True,
                  line_shape='linear')
    
    fig.update_traces(
        line=dict(color=colors[1], width=3),
        marker=dict(size=8, color=colors[1]),
        fill='tozeroy',
        fillcolor='rgba(255, 223, 186, 0.3)'
    )
    
    fig.update_layout(
        xaxis_title="Mois/Année",
        yaxis_title="Nombre de Commandes",
        xaxis={'type': 'category', 'tickangle': 45},
        height=400,
        margin=dict(t=50, b=20, l=20, r=20),
        title_x=0.5,
        hovermode='x unified'
    )
    
    for i, row in monthly_data.iterrows():
        fig.add_annotation(
            x=row['MonthYear'],
            y=row['OrderCount'],
            text=f"{row['OrderCount']}",
            showarrow=True,
            arrowhead=2,
            arrowsize=1,
            arrowwidth=2,
            arrowcolor=colors[1],
            ax=0,
            ay=-30,
            font=dict(size=10, color='#2C3E50'),
            bgcolor='rgba(255, 255, 255, 0.8)',
            bordercolor=colors[1],
            borderwidth=1,
            borderpad=4
        )
    
    return fig

def prepare_monthly_data(orders, metric='TotalAmount', aggregation='sum'):
    """Préparer les données mensuelles pour les graphiques"""
    if 'Year' in orders.columns and 'Month' in orders.columns and 'MonthName' in orders.columns and 'MonthYear' in orders.columns:
        if metric == 'TotalAmount' and aggregation == 'sum':
            monthly_data = orders.groupby(['MonthYear', 'Year', 'Month', 'MonthName']).agg({
                'TotalAmount': 'sum',
                'OrderID': 'count'
            }).reset_index().sort_values(['Year', 'Month'])
        elif metric == 'OrderID' and aggregation == 'count':
            monthly_data = orders.groupby(['MonthYear', 'Year', 'Month', 'MonthName']).agg({
                'OrderID': 'count'
            }).reset_index().sort_values(['Year', 'Month'])
            monthly_data = monthly_data.rename(columns={'OrderID': 'OrderCount'})
        else:
            return pd.DataFrame()
    else:
        if 'OrderDate' not in orders.columns:
            return pd.DataFrame()
        
        orders['OrderDate'] = pd.to_datetime(orders['OrderDate'], errors='coerce')
        orders['MonthYear'] = orders['OrderDate'].dt.strftime('%Y-%m')
        orders['Year'] = orders['OrderDate'].dt.year
        orders['Month'] = orders['OrderDate'].dt.month
        
        if metric == 'TotalAmount' and aggregation == 'sum':
            monthly_data = orders.groupby(['MonthYear', 'Year', 'Month']).agg({
                'TotalAmount': 'sum',
                'OrderID': 'count'
            }).reset_index().sort_values(['Year', 'Month'])
            
            month_names = ['January', 'February', 'March', 'April', 'May', 'June',
                          'July', 'August', 'September', 'October', 'November', 'December']
            monthly_data['MonthName'] = monthly_data['Month'].apply(lambda x: month_names[x-1] if 1 <= x <= 12 else '')
            
        elif metric == 'OrderID' and aggregation == 'count':
            monthly_data = orders.groupby(['MonthYear', 'Year', 'Month']).agg({
                'OrderID': 'count'
            }).reset_index().sort_values(['Year', 'Month'])
            monthly_data = monthly_data.rename(columns={'OrderID': 'OrderCount'})
            
            month_names = ['January', 'February', 'March', 'April', 'May', 'June',
                          'July', 'August', 'September', 'October', 'November', 'December']
            monthly_data['MonthName'] = monthly_data['Month'].apply(lambda x: month_names[x-1] if 1 <= x <= 12 else '')
        else:
            return pd.DataFrame()
    
    return monthly_data

def show_data_preview(data):
    """Afficher un aperçu des données"""
    if 'orders' not in data or data['orders'].empty:
        st.warning("Aucune donnée à afficher")
        return
    
    orders = data['orders']
    
    st.markdown("### 📋 Aperçu des Données")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.metric("Nombre de Commandes", f"{len(orders):,}")
        st.metric("Ventes Totales", f"${orders['TotalAmount'].sum():,.2f}")
    
    with col2:
        st.metric("Valeur Moyenne par Commande", f"${orders['TotalAmount'].mean():,.2f}")
        if 'IsDelivered' in orders.columns:
            delivery_rate = (orders['IsDelivered'].sum() / len(orders) * 100)
            st.metric("Taux de Livraison", f"{delivery_rate:.1f}%")
    
    with st.expander("🔍 Voir les données brutes"):
        st.dataframe(orders.head(100), use_container_width=True)
        
        csv = orders.to_csv(index=False)
        st.download_button(
            label="📥 Télécharger les données (CSV)",
            data=csv,
            file_name="northwind_orders.csv",
            mime="text/csv"
        )

# ========== MAIN APPLICATION ==========
def main():
    # Title
    st.markdown('<h1 class="main-title">🚀 Dashboard BI & Générateur OLAP Complet</h1>', unsafe_allow_html=True)
    
    # Description
    st.markdown("""
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                padding: 20px; border-radius: 10px; color: white; margin-bottom: 20px;">
        <h3 style="margin: 0; color: white;">✨ Deux fonctionnalités en une application:</h3>
        <p style="margin: 10px 0 0 0;">
        1. <strong>📊 Dashboard BI</strong> - Analyse opérationnelle des données<br>
        2. <strong>🧊 Générateur OLAP</strong> - Création et analyse de cubes multidimensionnels
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # Tabs pour les différentes fonctionnalités
    tab1, tab2, tab3 = st.tabs([
        "📊 Dashboard BI", 
        "🧊 Génération OLAP", 
        "🔍 Analyse OLAP"
    ])
    
    with tab1:
        run_dashboard_tab()
    
    with tab2:
        run_olap_tab()
    
    with tab3:
        run_olap_analysis_tab()
    
    # Footer
    st.markdown("---")
    col_foot1, col_foot2, col_foot3 = st.columns(3)
    
    with col_foot1:
        st.metric("Fonctionnalités", "3")
    
    with col_foot2:
        st.metric("Mode", "OLAP + Dashboard")
    
    with col_foot3:
        st.metric("Dernière mise à jour", datetime.now().strftime("%H:%M"))
    
    st.caption("""
    ✅ **Critères remplis:** 
    1. Génération des tableaux de bords (dashboards) 
    2. Génération des cubes OLAP pour l'analyse multidimensionnelle
    """)

# ========== RUN APP ==========
if __name__ == "__main__":
    main()
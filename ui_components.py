import streamlit as st

def inject_custom_css():
    st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cinzel:wght@400;700&family=MedievalSharp&display=swap');

/* Fundo escuro medieval */
.stApp {
    background-color: #0d0a08 !important;
    background-image: radial-gradient(circle, #1a1410 0%, #0d0a08 100%);
    color: #e5d8b0 !important;
    font-family: 'MedievalSharp', cursive;
}

h1, h2, h3, h4 {
    font-family: 'Cinzel', serif !important;
    color: #d4af37 !important; /* Dourado */
    text-shadow: 2px 2px 5px #000;
}

/* Estilização dos Botões como Magias/Ações */
.stButton>button {
    background: linear-gradient(180deg, #4a3320 0%, #2a1a10 100%) !important;
    border: 1px solid #d4af37 !important;
    color: #f1c40f !important;
    font-family: 'Cinzel', serif !important;
    font-weight: bold;
    box-shadow: 0px 4px 6px rgba(0,0,0,0.8);
    transition: all 0.3s ease;
    border-radius: 5px;
}

.stButton>button:hover {
    transform: scale(1.02);
    box-shadow: 0px 0px 15px #d4af37;
    border-color: #fff !important;
    color: #fff !important;
}

/* Animação do Mapa */
@keyframes pulseMap {
    0% { filter: brightness(0.9); }
    50% { filter: brightness(1.2); box-shadow: 0 0 8px rgba(255,255,255,0.1); }
    100% { filter: brightness(0.9); }
}
.cell-wrapper {
    position: relative;
    width: 100%;
    aspect-ratio: 1 / 1;
    border-radius: 4px;
    border: 1px solid #1e1e1e;
    padding: 0;
    margin: 0;
    animation: pulseMap 4s infinite alternate;
    z-index: 50;
    transition: filter 0.2s;
    display: flex;
    justify-content: center;
    align-items: center;
    font-size: 1.2vw; /* Escala com a tela */
}
.cell-wrapper:hover {
    filter: brightness(1.5) contrast(1.2);
}
</style>
    """, unsafe_allow_html=True)


def render_banner():
    st.image(r"C:\Users\Rians\.gemini\antigravity-ide\brain\1b800391-71e1-492b-a283-074922ba8405\microbox_epic_banner_1781563784302.png", use_container_width=True)


def render_map(world):
    st.subheader("🗺️ O Grande Mapa")
    st.caption("🟩 Planície | 🌲 Floresta (+C) | ⛰️ Montanha (+M) | 🏜️ Deserto (-C) | ❄️ Gelo (-C, Exaustão Dupla) | 💀 Terra Morta")
    
    cores_faccoes = {
        "azul": "#1f77b4",     # Azul
        "vermelha": "#d62728", # Vermelho
        "verde": "#2ca02c"     # Verde
    }
    
    tamanho_grade = world.mapa.size
    html_grid = f"""<div style="display: grid; grid-template-columns: repeat({tamanho_grade}, 1fr); gap: 2px;">"""
    
    for y in range(tamanho_grade):
        for x in range(tamanho_grade):
            cell = world.mapa.grid[y][x]
            g_cor = cores_faccoes.get(cell.owner_id, "#333333")
            
            html_grid += f"""<div class="cell-wrapper" title="({x},{y}) Bioma: {cell.biome.upper()} | Dono: {cell.owner_id}" style="background-color: {g_cor};">
{cell.emoji if cell.emoji != "🟩" else ""}
</div>"""
            
    html_grid += "</div>"
    st.markdown(html_grid, unsafe_allow_html=True)


def render_faction_controls(world):
    st.subheader("⚙️ Inspeção da Facção")
    
    fac_ids = [k for k, v in world.faccoes.items() if v.status == "vivo"]
    if not fac_ids:
        st.write("Todas as facções foram destruídas.")
        return
        
    fac_id = st.selectbox("Selecione a Facção:", fac_ids)
    faccao = world.faccoes[fac_id]
    
    cor_simbolo = "🟦" if fac_id == "azul" else "🟥" if fac_id == "vermelha" else "🟩"
    
    st.markdown(f"### {cor_simbolo} {faccao.nome.upper()}")
    st.markdown(f"**Territórios Conquistados:** {faccao.territorios}")
    
    colA, colB = st.columns(2)
    colA.markdown(f"❤️ População: **{faccao.populacao}**\n\n🍖 Comida: **{faccao.comida}**")
    colB.markdown(f"💰 Ouro: **{faccao.ouro}**\n\n🪵 Materiais: **{faccao.materiais}**")
    
    st.divider()
    
    tracos_disponiveis = [
        "Mercantil", "Expansionista", "Isolacionista", 
        "Pacifista", "Religioso", "Belicista", "Sábio", "Caótico"
    ]
    
    novo_traco = st.selectbox(
        "Personalidade atual (Modo Deus):",
        options=tracos_disponiveis,
        index=tracos_disponiveis.index(faccao.traco_personalidade) if faccao.traco_personalidade in tracos_disponiveis else 0,
        key=f"traco_{fac_id}"
    )
    
    if novo_traco != faccao.traco_personalidade:
        faccao.traco_personalidade = novo_traco
        
    st.divider()
    st.write("**🧠 Última Decisão (IA):**")
    if faccao.ultima_acao:
        st.code(faccao.ultima_acao, language="json")
    else:
        st.write("Nenhuma ação no primeiro turno.")

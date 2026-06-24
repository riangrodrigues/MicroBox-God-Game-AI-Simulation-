import nest_asyncio
nest_asyncio.apply()

import streamlit as st
import os
from langchain_core.messages import HumanMessage
from engine import WorldState
from events import apply_fixed_event
from agents import get_faction_decision, get_world_chronicle, get_god_decision
from ui_components import inject_custom_css, render_banner, render_map, render_faction_controls

# Configuração da página Streamlit
st.set_page_config(page_title="MicroBox - God Game", layout="wide")
inject_custom_css()
render_banner()

if "world_state" not in st.session_state:
    st.session_state.world_state = WorldState()

world = st.session_state.world_state
st.title(f"🌍 Mundo de MicroBox - Turno {world.turno_atual}")

# Autenticação NVIDIA
nvidia_api_key = os.environ.get("NVIDIA_API_KEY")
if nvidia_api_key:
    nvidia_api_key = nvidia_api_key.encode("ascii", "ignore").decode().strip()
    os.environ["NVIDIA_API_KEY"] = nvidia_api_key

if not nvidia_api_key:
    st.warning("⚠️ Chave NVIDIA_API_KEY não encontrada nas variáveis de ambiente.")
    api_key_input = st.text_input("NVIDIA API Key:", type="password")
    if api_key_input:
        cleaned_key = api_key_input.encode("ascii", "ignore").decode().strip()
        os.environ["NVIDIA_API_KEY"] = cleaned_key
        st.rerun()
else:
    from langchain_nvidia_ai_endpoints import ChatNVIDIA
    os.environ["OPENAI_API_KEY"] = nvidia_api_key
    os.environ["OPENAI_API_BASE"] = "https://integrate.api.nvidia.com/v1"
    FALLBACK_MODELS = [
        "openai/moonshotai/kimi-k2.6",
        "openai/z-ai/glm-5.1",
        "nvidia/nemotron-3-super-120b-a12b",
        "nvidia/nemotron-3-ultra-550b-a55b",
        "meta/llama-3.3-70b-instruct"
    ]

    # Layout de 3 Colunas
    col1, col2, col3 = st.columns([2, 1, 1])

    with col1:
        render_map(world)

    with col2:
        render_faction_controls(world)

    with col3:
        st.subheader("⚡ Mesa de Deus")
        
        st.markdown("**Eventos Rápidos**")
        ev_catastoficos = st.selectbox("Catástrofes:", ["Nenhum", "Praga dos Gafanhotos", "Inverno Rigoroso", "Rebelião de Escravos"])
        ev_beneficos = st.selectbox("Bênçãos:", ["Nenhum", "Era de Fartura", "Febre do Ouro", "Bênção dos Deuses", "Trégua Mundial"])
        
        st.markdown("**A Ordem Divina (Sandbox LLM)**")
        texto_deus = st.text_area("Descreva o que deve acontecer no mundo:", placeholder="Ex: A facção azul ganha 500 de Ouro.")
        
        if st.button("▶️ Próximo Turno", type="primary", use_container_width=True):
            logs_iniciais = []
            
            # 1. Executa Botões de Eventos Fixos
            if ev_catastoficos != "Nenhum":
                logs_iniciais.extend(apply_fixed_event(world, ev_catastoficos))
            if ev_beneficos != "Nenhum":
                logs_iniciais.extend(apply_fixed_event(world, ev_beneficos))
                
            # 2. Executa a Ordem Divina (LLM) E APLICA IMEDIATAMENTE NO MOTOR
            if texto_deus.strip():
                with st.spinner("O Agente Divino está reescrevendo a realidade..."):
                    from events import apply_god_event
                    god_json = None
                    for model in FALLBACK_MODELS:
                        try:
                            god_json = get_god_decision(texto_deus, model)
                            break
                        except Exception as e:
                            print(f"[GodAgent] {model} falhou: {e}")
                    
                    if god_json:
                        # INJEÇÃO DA LORE DE DEUS: A facção e a crônica precisam saber o "sabor" da punição
                        logs_iniciais.append(f"⚡ [A MÃO DE DEUS INTERVÉM (NARRATIVA DIVINA E MITOLÓGICA)]: \"{texto_deus.strip()}\"")
                        logs_iniciais.extend(apply_god_event(world, god_json))
                        world.sincronizar_territorios() # Força o update do mapa pro turno
            
            # String consolidada das intervenções para avisar as facções do que acabou de acontecer
            texto_intervencao = "\n".join(logs_iniciais)
            
            # 3. Deliberação das IAs (Facções) com Memória de 3 turnos E ciência do que Deus fez
            with st.spinner("As Mentes das Facções estão deliberando..."):
                fronteiras = world.mapa.get_fronteiras()
                historico_recente = [item['resumo_tecnico'] for item in world.log_historico]
                historico_recente = historico_recente[::-1]
                
                for faccao in world.faccoes.values():
                    if faccao.status == "vivo":
                        resposta_json = None
                        for model in FALLBACK_MODELS:
                            try:
                                resposta_json = get_faction_decision(
                                    faccao, world.evento_global_ativo, model, fronteiras, world.ofertas_comercio, historico_recente, texto_intervencao
                                )
                                break
                            except Exception as e:
                                print(f"[FactionAgent] {model} falhou: {e}")
                                
                        faccao.ultima_acao = resposta_json or '{"raciocinio": "Silêncio divino.", "acoes_declaradas": []}'
                
            # 4. Motor Engine Resolve a Física (ações ativas e passivas)
            with st.spinner("O Motor está resolvendo a física e o Cronista escrevendo..."):
                logs_engine = world.processar_turno_passivo()
                
                log_completo = texto_intervencao + "\n" + logs_engine
                
                cronica = "Os registros se perderam nas areias do tempo (Falha nas IAs)."
                for model in FALLBACK_MODELS:
                    try:
                        cronica = get_world_chronicle(log_completo, world.evento_global_ativo, model)
                        break
                    except Exception as e:
                        print(f"[ChronicleAgent] {model} falhou: {e}")
                
                entrada_historico = {
                    "turno": world.turno_atual - 1,
                    "cronica": cronica,
                    "resumo_tecnico": log_completo
                }
                world.log_historico.insert(0, entrada_historico)
                
            st.rerun()

# --- FORA DAS COLUNAS (LARGURA TOTAL DA TELA) ---
st.divider()
st.subheader("📜 Feed de Notícias")
if not world.log_historico:
    st.write("*(Nenhum evento histórico ocorreu ainda)*")
else:
    for i, entrada in enumerate(world.log_historico):
        with st.expander(f"Turno {entrada['turno']}", expanded=(i == 0)):
            st.markdown(f"*{entrada['cronica']}*")
            st.divider()
            st.markdown("🛠️ **Auditoria do Motor:**")
            st.markdown(f"<div style='white-space: pre-wrap; font-family: monospace; background-color: #1a1a1a; padding: 10px; border-radius: 5px; color: #d4af37;'>{entrada['resumo_tecnico']}</div>", unsafe_allow_html=True)

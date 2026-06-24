import json
from crewai import Agent, Task, Crew

def get_faction_decision(faccao, evento_global_atual, llm, fronteiras, ofertas_comercio, historico_recente, intervencao_divina_agora):
    agente = Agent(
        role=f"Líder da {faccao.nome}",
        goal="Garantir a sobrevivência e supremacia do seu povo num mundo dinâmico e perigoso.",
        backstory=f"""Você é o líder supremo da {faccao.nome}. O traço principal da sua cultura é ser {faccao.traco_personalidade}.
Sua missão é avaliar os recursos atuais do seu povo, as ameaças dos vizinhos e o evento global atual para declarar a sua AÇÃO NO TURNO.
Você PODE escolher até DUAS das ações do MANUAL OFICIAL DE AÇÕES, mas cuidado: A segunda ação cobrará um Imposto de Exaustão brutal!""",
        llm=llm,
        verbose=False,
        allow_delegation=False
    )

    minhas_ofertas = [o for o in ofertas_comercio if o["para"] == faccao.id]
    aviso_ofertas = ""
    if minhas_ofertas:
        aviso_ofertas = "\n📜 OFERTAS DE COMÉRCIO PENDENTES:"
        for o in minhas_ofertas:
            aviso_ofertas += f"\n- {o['nome_de']} lhe ofereceu um contrato: Eles dão {o['da_qtd']} {o['da_tipo'].upper()} e querem {o['pede_qtd']} {o['pede_tipo'].upper()} seus. Para fechar negócio, declare a ação 'ACEITAR COMERCIO {o['nome_de']}'"

    inimigos_na_fronteira = list(fronteiras.get(faccao.id, []))
    aviso_fronteira = ""
    if inimigos_na_fronteira:
        aviso_fronteira = f"\n⚠️ ALERTA DE FRONTEIRA: Seus territórios encostaram fisicamente nas seguintes facções: {', '.join(inimigos_na_fronteira)}! Você pode INVADIR elas para roubar terras!"
    else:
        aviso_fronteira = "\n🛡️ Fronteira Segura: Você não faz fronteira com ninguém no Mapa. Foque no alcance global (Sabotar, Expedição, Comércio) ou expansão (Fomento)."

    # Limite de memória para evitar sobrecarga (Rate Limit) e dar foco
    memoria_janela = "\n".join(historico_recente[-3:]) if historico_recente else "O mundo acaba de nascer."

    aviso_deus = ""
    if intervencao_divina_agora:
        aviso_deus = f"\n⚡ A MÃO DE DEUS AGIU AGORA MESMO:\n{intervencao_divina_agora}\nVerifique EXATAMENTE o que Deus fez (A NARRATIVA MITOLÓGICA) e se ele te puniu ou te abençoou. No seu 'raciocinio', justifique suas ações citando o que Deus conjurou (ex: se ele mandou um dragão, mencione o dragão)!\n"

    descricao_tarefa = f"""
Analise o status atual e decida o foco do seu império.
STATUS ATUAL DO SEU POVO:
- Territórios: {faccao.territorios}
- População: {faccao.populacao}
- Comida: {faccao.comida}
- Recursos: {faccao.materiais}
- Ouro: {faccao.ouro}
{aviso_fronteira}
{aviso_ofertas}
{aviso_deus}
HISTÓRICO RECENTE DO MUNDO (Últimos Turnos):
{memoria_janela}

STATUS GLOBAL:
- Evento Ativo no Mundo: {evento_global_atual}

MANUAL DE AÇÕES DISPONÍVEIS (Escolha 1 ou 2. Se escolher 2, você pagará Imposto de Exaustão!):
1. SABOTAR [Nome da Facção] (Custa 10 Ouro, exige Materiais altos. Destrói 30% da Comida/Pop inimiga à distância)
2. EXPEDICAO [Nome da Facção] (Custa 20 Comida. Rouba 30% do Ouro e Materiais inimigos à distância)
3. OFERECER COMERCIO [Nome da Facção] [Qtd] [Recurso] POR [Qtd] [Recurso] (Sintaxe livre. Exige fundos.)
4. ACEITAR COMERCIO [Nome da Facção] (Apenas válido se você tiver Oferta Pendente.)
5. INVADIR [Nome da Facção] (Custa 10 População e 10 Materiais. ROUBA TERRITÓRIOS! APENAS se houver alerta de fronteira)
6. CULTIVAR (Gera Comida baseado na quantidade de territórios)
7. MINERAR (Gera Ouro e Materiais baseado na quantidade de territórios)
8. EXPANDIR (Custa 20 Pop e 10 Comida. Conquista 1 terra neutra pacificamente)
9. CONSTRUIR MARAVILHA (Custa 50 Ouro, 50 Materiais. Confere um marco histórico global)

REGRAS DE RESPOSTA:
Pense estrategicamente. Retorne APENAS um formato JSON rígido com duas chaves:
1. "raciocinio": Uma frase curta explicando o porquê da sua decisão (se Deus alterou seus status, mencione isso como se fosse um milagre ou desastre divino!).
2. "acoes_declaradas": UMA LISTA (Array JSON) de Strings contendo 1 ou 2 intenções exatas conforme o manual.
"""
    tarefa = Task(
        description=descricao_tarefa,
        expected_output="Um JSON válido contendo as chaves 'raciocinio' e 'acoes_declaradas' (lista de strings).",
        agent=agente
    )

    crew = Crew(agents=[agente], tasks=[tarefa], verbose=False)
    result = crew.kickoff()
    return result.raw

def get_world_chronicle(logs_matematicos, evento_global_atual, llm):
    agente_mundo = Agent(
        role="Cronista Histórico de MicroBox",
        goal="Narrar os acontecimentos do mundo de forma épica, resumindo dados secos em crônica.",
        backstory="Você é um historiador. Traduza os cálculos do turno numa narrativa de 2 parágrafos. Dramático e sério.",
        llm=llm,
        verbose=False,
        allow_delegation=False
    )

    tarefa = Task(
        description=f"Crônica do turno.\nLeia os LOGS. Se houver trechos com '⚡ [A MÃO DE DEUS INTERVÉM (NARRATIVA DIVINA E MITOLÓGICA)]', VOCÊ DEVE INCORPORAR E DESCREVER EXATAMENTE A MITOLOGIA/LORE CITADA LÁ (Ex: A aparição de um dragão, um anjo, etc) como o grande catalisador das mudanças matemáticas! MAS ATENÇÃO: É obrigatório narrar o que AS FACÇÕES FIZERAM TAMBÉM (invasões, sabotagens, expansão ou cultivo)! Não ignore as ações mortais.\nLOGS:\n{logs_matematicos[-1] if logs_matematicos else ''}\nEVENTO GLOBAL:\n{evento_global_atual}\n\n[REGRA ABSOLUTA]: Você DEVE escrever a sua resposta ESTRITAMENTE em Português do Brasil claro, dramático e gramaticalmente perfeito.",
        expected_output="Dois parágrafos dramáticos. Um focado fortemente nos mitos/eventos globais/divinos (se houver, e usando as palavras do próprio Deus citadas nos logs) e o outro OBRIGATORIAMENTE focado nas guerras, comércio e deliberações das facções.",
        agent=agente_mundo
    )

    crew = Crew(agents=[agente_mundo], tasks=[tarefa], verbose=False)
    result = crew.kickoff()
    return result.raw

def get_god_decision(texto_usuario, llm):
    """Lê a intenção textual do jogador e traduz para JSON imperativo do motor."""
    agente_deus = Agent(
        role="Interpretador Divino",
        goal="Traduzir ordens livres de linguagem natural para arrays JSON rigorosos de comandos matemáticos de jogo.",
        backstory="Você é a ponte entre a Ordem do Deus (O Jogador) e o Código-Fonte. Você deve deduzir a intenção e mapear para JSON.",
        llm=llm,
        verbose=False,
        allow_delegation=False
    )
    
    tarefa = Task(
        description=f"""O Deus supremo ordenou: "{texto_usuario}"
Traduza essa ordem em um Array JSON para o motor.

Regras de Mapeamento:
1. Ações contra facções -> "action": "modify_faction"
   - "target": id exato ("azul", "vermelha", "verde")
   - "attribute": "populacao", "comida", "ouro", "materiais", "territorios"
   - "value": número inteiro (ex: -50, 100)
   - "relative": true (se é adição/subtração) ou false (se é para fixar um valor absoluto).

2. Ações de corrupção/mudança de bioma num território -> "action": "modify_biome"
   - "target": id exato da facção dona ("azul", "vermelha", "verde")
   - "biome": bioma exato ("planicie", "floresta", "montanha", "deserto", "terramorta", "gelo")

Exemplo de saída esperada (APENAS ESTE JSON):
[
  {{"action": "modify_faction", "target": "vermelha", "attribute": "populacao", "value": -50, "relative": true}},
  {{"action": "modify_biome", "target": "verde", "biome": "terramorta"}}
]
""",
        expected_output="Um array JSON contendo as chaves action, target, e outras descritas na regra.",
        agent=agente_deus
    )
    
    crew = Crew(agents=[agente_deus], tasks=[tarefa], verbose=False)
    result = crew.kickoff()
    return result.raw

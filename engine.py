import json
import re
from models import Faction
from map import WorldMap
from events import apply_god_event

class WorldState:
    def __init__(self):
        self.turno_atual = 1
        self.evento_global_ativo = "Nenhum"
        self.clima = "Normal"
        self.log_historico = []
        self.ofertas_comercio = []
        
        self.faccoes = {
            "azul": Faction(id="azul", nome="Império Azul", traco_personalidade="Mercantil"),
            "vermelha": Faction(id="vermelha", nome="Horda Vermelha", traco_personalidade="Expansionista"),
            "verde": Faction(id="verde", nome="Nação Verde", traco_personalidade="Isolacionista")
        }
        
        self.mapa = WorldMap(size=10)
        # Assinala territórios iniciais
        self.mapa.spawn_factions(["azul", "vermelha", "verde"])
        
        self.god_ordem_pendente = None # Se o usuario digitou uma ordem de Deus

    def sincronizar_territorios(self):
        stats = self.mapa.get_factions_stats()
        for f_id, faccao in self.faccoes.items():
            if f_id in stats:
                faccao.territorios = stats[f_id]["count"]
            else:
                faccao.territorios = 0
                if faccao.status == "vivo":
                    faccao.status = "morto"
                    faccao.populacao = 0

    def processar_turno_passivo(self):
        logs_turno = []
        novas_ofertas = []
        
        # Sincroniza fisicamente antes
        self.sincronizar_territorios()
        stats_mapa = self.mapa.get_factions_stats()
        
        estado_anterior = {}
        for f_id, faccao in self.faccoes.items():
            estado_anterior[f_id] = {
                "populacao": faccao.populacao,
                "comida": faccao.comida,
                "ouro": faccao.ouro,
                "materiais": faccao.materiais,
                "territorios": faccao.territorios
            }
        
        # 1. Resolver Ações Ativas
        for f_id, faccao in self.faccoes.items():
            if faccao.status != "vivo" or not faccao.ultima_acao:
                continue
            
            try:
                clean_json = faccao.ultima_acao.replace("```json", "").replace("```", "").strip()
                decisao = json.loads(clean_json)
                acoes_raw = decisao.get("acoes_declaradas", [])
                
                if not acoes_raw and "acao_declarada" in decisao:
                    acoes_raw = decisao["acao_declarada"]
                if isinstance(acoes_raw, str):
                    acoes_raw = [acoes_raw]
                
                raciocinio = decisao.get("raciocinio", "Sem raciocínio.")
                logs_turno.append(f"A facção {faccao.nome} raciocinou: {raciocinio}")
                
                for index, acao in enumerate(acoes_raw):
                    acao = acao.upper()
                    if index == 1:
                        # Bioma Gelo dobra custo de exaustão
                        custo_exaustao = 40
                        if stats_mapa.get(f_id, {}).get("ice_count", 0) > 0:
                            custo_exaustao = 80
                            
                        if faccao.comida >= custo_exaustao:
                            faccao.comida -= custo_exaustao
                            logs_turno.append(f"⚡ [TURNO DUPLO] {faccao.nome} pagou {custo_exaustao} Comida de Imposto de Exaustão para a ação: {acao}!")
                        else:
                            logs_turno.append(f"⚠️ [FALHA DE EXAUSTÃO] {faccao.nome} tentou fazer um turno duplo ({acao}), mas não possuía {custo_exaustao} Comida extra.")
                            break
                            
                    logs_turno.append(f"A facção {faccao.nome} decidiu: {acao} (Motivo: {raciocinio})")
                    self._resolver_acao(faccao, acao, logs_turno, novas_ofertas, stats_mapa.get(faccao.id, {}))
                    
            except Exception as e:
                logs_turno.append(f"[ERRO] {faccao.nome} tentou agir, mas falhou na comunicação: {str(e)}")

        self.ofertas_comercio = novas_ofertas

        # 2. Lógica passiva (Consumo e Geração via Biomas)
        logs_turno.append("\n--- CÁLCULOS PASSIVOS DE FIM DE TURNO ---")
        
        praga = self.evento_global_ativo == "Praga"
        fartura = self.evento_global_ativo == "Fartura"
        febre = self.evento_global_ativo == "Febre Ouro"
        
        for f_id, faccao in self.faccoes.items():
            if faccao.status == "vivo":
                s = stats_mapa.get(f_id, {"food_mod": 0, "mat_mod": 0})
                
                # Food Generation
                f_mod = s["food_mod"]
                ganho_comida = int(faccao.territorios * 5 * f_mod)
                if praga: ganho_comida = 0
                if fartura: ganho_comida *= 2
                ganho_comida = max(0, ganho_comida)
                
                # Material/Ouro Generation
                m_mod = s["mat_mod"]
                ganho_mat = int(faccao.territorios * 2 * m_mod)
                ganho_ouro = int(faccao.territorios * 1 * m_mod)
                if febre:
                    ganho_mat *= 3
                    ganho_ouro *= 3
                ganho_mat = max(0, ganho_mat)
                ganho_ouro = max(0, ganho_ouro)
                
                faccao.comida += ganho_comida
                faccao.materiais += ganho_mat
                faccao.ouro += ganho_ouro
                
                logs_da_faccao = faccao.apply_passive_update()
                
                resumo_passivo = f"⚙️ [PASSIVA BIOMAS] {faccao.nome} Colheu: +{ganho_comida} Comida | Minerou: +{ganho_mat} Materiais, +{ganho_ouro} Ouro."
                logs_turno.append(resumo_passivo)
                logs_turno.extend(logs_da_faccao)
                
        # 3. Cálculo do Balanço Final
        logs_turno.append("\n--- BALANÇO GERAL (SALDO LÍQUIDO) ---")
        for f_id, faccao in self.faccoes.items():
            if faccao.status == "vivo" or estado_anterior[f_id]["populacao"] > 0:
                ant = estado_anterior[f_id]
                diff_pop = faccao.populacao - ant["populacao"]
                diff_comida = faccao.comida - ant["comida"]
                diff_ouro = faccao.ouro - ant["ouro"]
                diff_materiais = faccao.materiais - ant["materiais"]
                diff_terr = faccao.territorios - ant["territorios"]
                
                def fmt(val): return f"+{val}" if val > 0 else str(val)
                resumo = f"📊 {faccao.nome}: População {fmt(diff_pop)} | Comida {fmt(diff_comida)} | Ouro {fmt(diff_ouro)} | Materiais {fmt(diff_materiais)} | Territórios {fmt(diff_terr)}"
                logs_turno.append(resumo)
        
        self.turno_atual += 1
        self.evento_global_ativo = "Nenhum" # Reseta o evento global pro proximo turno
        return "\n".join(logs_turno)

    def _resolver_acao(self, faccao, acao, logs_turno, novas_ofertas, map_stats):
        alvo_faccao = None
        for a_id, a_faccao in self.faccoes.items():
            if (a_faccao.nome.upper() in acao or a_faccao.id.upper() in acao) and a_faccao.id != faccao.id:
                alvo_faccao = a_faccao
                break

        if self.evento_global_ativo == "Tregua" and ("SABOTAR" in acao or "INVADIR" in acao):
            logs_turno.append(f"🕊️ [TRÉGUA MUNDIAL] Ação bélica ({acao}) bloqueada por decreto Divino.")
            return

        if "SABOTAR" in acao:
            self._processar_sabotagem(faccao, alvo_faccao, logs_turno)
        elif "EXPEDICAO" in acao:
            self._processar_expedicao(faccao, alvo_faccao, logs_turno)
        elif "OFERECER COMERCIO" in acao:
            self._processar_oferecer_comercio(faccao, alvo_faccao, acao, logs_turno, novas_ofertas)
        elif "ACEITAR COMERCIO" in acao:
            self._processar_aceitar_comercio(faccao, alvo_faccao, logs_turno)
        elif "INVADIR" in acao:
            self._processar_invasao(faccao, alvo_faccao, logs_turno)
        elif "CONSTRUIR MARAVILHA" in acao:
            self._processar_maravilha(faccao, logs_turno)
        else:
            self._processar_fomento(faccao, acao, logs_turno, map_stats)

    def _processar_maravilha(self, faccao, logs_turno):
        if faccao.ouro >= 50 and faccao.materiais >= 50:
            faccao.ouro -= 50
            faccao.materiais -= 50
            # Efeito simbólico por enquanto
            logs_turno.append(f"🏛️ [MARAVILHA] {faccao.nome} construiu uma Grande Maravilha! [-50 Ouro, -50 Materiais] (Ainda sem efeito passivo).")
        else:
            logs_turno.append(f"❌ [ERRO] {faccao.nome} tentou CONSTRUIR MARAVILHA mas não tinha 50 Ouro e 50 Materiais.")

    def _processar_sabotagem(self, faccao, alvo_faccao, logs_turno):
        if not alvo_faccao or alvo_faccao.status != "vivo":
            logs_turno.append(f"❌ [ERRO] Alvo inválido para SABOTAR.")
            return
        if faccao.ouro < 10:
            logs_turno.append(f"❌ [ERRO] {faccao.nome} tentou SABOTAR mas não tinha Ouro (10) suficiente.")
            return

        faccao.ouro -= 10
        if faccao.materiais >= alvo_faccao.materiais:
            alvo_faccao.comida = max(0, alvo_faccao.comida - 30)
            alvo_faccao.populacao = max(0, alvo_faccao.populacao - 10)
            logs_turno.append(f"🗡️ [SABOTAGEM] Os espiões de {faccao.nome} infiltraram {alvo_faccao.nome}! [-10 Ouro] -> Inimigo: [-30 Comida, -10 População]")
        else:
            logs_turno.append(f"🛡️ [FALHA] {faccao.nome} tentou sabotar {alvo_faccao.nome}, mas sua tecnologia não superou a defesa! [-10 Ouro]")

    def _processar_expedicao(self, faccao, alvo_faccao, logs_turno):
        if self.evento_global_ativo == "Inverno":
            logs_turno.append(f"❄️ [INVERNO] Expedição de {faccao.nome} cancelada devido a nevascas extremas.")
            return
            
        if not alvo_faccao or alvo_faccao.status != "vivo":
            logs_turno.append(f"❌ [ERRO] Alvo inválido para EXPEDICAO.")
            return
        if faccao.comida < 20:
            logs_turno.append(f"❌ [ERRO] {faccao.nome} não tinha Comida (20) para marchar em uma Expedição.")
            return

        faccao.comida -= 20
        poder_atacante = faccao.populacao + faccao.materiais
        poder_defensor = alvo_faccao.populacao + alvo_faccao.materiais
        
        if poder_atacante > poder_defensor:
            roubo_ouro = int(alvo_faccao.ouro * 0.3)
            roubo_materiais = int(alvo_faccao.materiais * 0.3)
            alvo_faccao.ouro -= roubo_ouro
            alvo_faccao.materiais -= roubo_materiais
            faccao.ouro += roubo_ouro
            faccao.materiais += roubo_materiais
            logs_turno.append(f"🔥 [Pilhagem] A Expedição de {faccao.nome} varreu {alvo_faccao.nome}! [-20 Comida] -> Ganhou: [+{roubo_ouro} Ouro, +{roubo_materiais} Materiais]")
        else:
            perda_pop = int(faccao.populacao * 0.15)
            faccao.populacao = max(0, faccao.populacao - perda_pop)
            logs_turno.append(f"💀 [DERROTA] A Expedição de {faccao.nome} foi esmagada pelo poderio de {alvo_faccao.nome}! [-20 Comida, -{perda_pop} População]")

    def _processar_oferecer_comercio(self, faccao, alvo_faccao, acao, logs_turno, novas_ofertas):
        if not alvo_faccao or alvo_faccao.status != "vivo":
            logs_turno.append(f"❌ [ERRO] Alvo inválido para OFERECER COMERCIO.")
            return

        match = re.search(r"OFERECER COMERCIO.*?(\d+)\s+(OURO|COMIDA|MATERIAIS)\s+POR\s+(\d+)\s+(OURO|COMIDA|MATERIAIS)", acao)
        if not match:
            logs_turno.append(f"❌ [FALHA DE COMUNICAÇÃO] {faccao.nome} tentou negociar, mas o contrato estava mal escrito: {acao}")
            return

        da_qtd, da_tipo, pede_qtd, pede_tipo = int(match.group(1)), match.group(2).lower(), int(match.group(3)), match.group(4).lower()
        
        if getattr(faccao, da_tipo) >= da_qtd:
            novas_ofertas.append({
                "de": faccao.id, "para": alvo_faccao.id,
                "da_qtd": da_qtd, "da_tipo": da_tipo,
                "pede_qtd": pede_qtd, "pede_tipo": pede_tipo,
                "nome_de": faccao.nome
            })
            logs_turno.append(f"📜 [DIPLOMACIA] {faccao.nome} enviou emissários para {alvo_faccao.nome} oferecendo {da_qtd} {da_tipo.title()} por {pede_qtd} {pede_tipo.title()}. Aguardando resposta.")
        else:
            logs_turno.append(f"❌ [CALOTE] {faccao.nome} tentou oferecer {da_qtd} {da_tipo}, mas os cofres estão vazios!")

    def _processar_aceitar_comercio(self, faccao, alvo_faccao, logs_turno):
        if not alvo_faccao:
            logs_turno.append(f"❌ [ERRO] Alvo inválido para ACEITAR COMERCIO.")
            return

        oferta_encontrada = next((o for o in self.ofertas_comercio if o["para"] == faccao.id and o["de"] == alvo_faccao.id), None)
        if not oferta_encontrada:
            logs_turno.append(f"👻 [PARANOIA] {faccao.nome} tentou aceitar uma oferta de {alvo_faccao.nome} que não existe mais ou nunca existiu.")
            return

        oferecedor = self.faccoes[alvo_faccao.id]
        if getattr(oferecedor, oferta_encontrada["da_tipo"]) >= oferta_encontrada["da_qtd"] and \
           getattr(faccao, oferta_encontrada["pede_tipo"]) >= oferta_encontrada["pede_qtd"]:
            
            setattr(oferecedor, oferta_encontrada["da_tipo"], getattr(oferecedor, oferta_encontrada["da_tipo"]) - oferta_encontrada["da_qtd"])
            setattr(faccao, oferta_encontrada["da_tipo"], getattr(faccao, oferta_encontrada["da_tipo"]) + oferta_encontrada["da_qtd"])
            
            setattr(faccao, oferta_encontrada["pede_tipo"], getattr(faccao, oferta_encontrada["pede_tipo"]) - oferta_encontrada["pede_qtd"])
            setattr(oferecedor, oferta_encontrada["pede_tipo"], getattr(oferecedor, oferta_encontrada["pede_tipo"]) + oferta_encontrada["pede_qtd"])
            
            logs_turno.append(f"🤝 [COMÉRCIO FECHADO] {faccao.nome} aceitou a oferta de {oferecedor.nome}! [+{oferta_encontrada['da_qtd']} {oferta_encontrada['da_tipo'].title()}, -{oferta_encontrada['pede_qtd']} {oferta_encontrada['pede_tipo'].title()}]")
        else:
            logs_turno.append(f"💸 [CRISE ECONÔMICA] {faccao.nome} aceitou a oferta de {oferecedor.nome}, mas um dos lados quebrou e não pôde pagar. Negócio cancelado!")

    def _processar_invasao(self, faccao, alvo_faccao, logs_turno):
        if self.evento_global_ativo == "Inverno":
            logs_turno.append(f"❄️ [INVERNO] Invasão de {faccao.nome} cancelada devido a nevascas extremas.")
            return
            
        if not alvo_faccao or alvo_faccao.status != "vivo":
            logs_turno.append(f"❌ [ERRO] Alvo inválido para INVADIR.")
            return

        fronteiras_fisicas = self.mapa.get_fronteiras()
        if alvo_faccao.id not in fronteiras_fisicas.get(faccao.id, set()):
            logs_turno.append(f"❌ [ERRO TÁTICO] {faccao.nome} gritou ataque físico (INVADIR), mas eles ainda não fazem fronteira com {alvo_faccao.nome} no Mapa!")
            return

        if faccao.populacao < 30 or faccao.materiais < 10:
            logs_turno.append(f"❌ [ERRO] {faccao.nome} não tem poder humano/bélico para INVADIR.")
            return

        faccao.populacao -= 10
        faccao.materiais -= 10
        se_vence = (faccao.populacao * 1.5) > alvo_faccao.populacao
        
        if se_vence:
            # Rouba territorio fisicamente do mapa
            success, cell = self.mapa.steal_territory(faccao.id, alvo_faccao.id)
            if success:
                faccao.territorios += 1
                alvo_faccao.territorios = max(0, alvo_faccao.territorios - 1)
                alvo_faccao.populacao = max(0, alvo_faccao.populacao - 25)
                logs_turno.append(f"⚔️ [GUERRA] {faccao.nome} invadiu {alvo_faccao.nome} e VENCEU! Anexou região ({cell.x},{cell.y})! Custo: [-10 Pop, -10 Materiais]. Inimigo: [-25 Pop, -1 Território]")
            else:
                logs_turno.append(f"⚔️ [GUERRA ESTRANHA] {faccao.nome} venceu, mas não encontrou territórios físicos para roubar?")
        else:
            faccao.populacao = max(0, faccao.populacao - 30)
            logs_turno.append(f"🩸 [BANHO DE SANGUE] A Invasão de {faccao.nome} falhou contra {alvo_faccao.nome}! Custo total: [-40 População, -10 Materiais]")

    def _processar_fomento(self, faccao, acao, logs_turno, map_stats):
        if "CULTIVAR" in acao:
            ganho_comida = 20 + int(faccao.territorios * 3 * map_stats.get("food_mod", 1))
            faccao.comida += ganho_comida
            logs_turno.append(f"🌾 [FOMENTO] {faccao.nome} cultivou ativamente a terra! [+{ganho_comida} Comida]")
        elif "MINERAR" in acao:
            ganho = 10 + int(faccao.territorios * 2 * map_stats.get("mat_mod", 1))
            faccao.ouro += ganho
            faccao.materiais += ganho
            logs_turno.append(f"⛏️ [FOMENTO] {faccao.nome} bateu as picaretas! [+{ganho} Ouro, +{ganho} Materiais]")
        elif "EXPANDIR" in acao:
            if faccao.populacao >= 20 and faccao.comida >= 10:
                success, cell = self.mapa.expand_territory(faccao.id)
                if success:
                    faccao.territorios += 1
                    faccao.populacao -= 5
                    faccao.comida -= 10
                    logs_turno.append(f"🗺️ [EXPANSÃO] O povo de {faccao.nome} colonizou as coordenadas livres ({cell.x}, {cell.y})! [-5 Pop, -10 Comida]")
                else:
                    logs_turno.append(f"🗺️ [LIMITES] {faccao.nome} tentou EXPANDIR, mas não há mais terras livres adjacentes!")
            else:
                logs_turno.append(f"⚠️ [FALHA] {faccao.nome} tentou EXPANDIR mas precisa de 20 Pop e 10 Comida.")
        else:
            logs_turno.append(f"🤔 {faccao.nome} tomou a ação misteriosa: {acao}. Sem efeito prático.")

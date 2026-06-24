import json

def apply_fixed_event(world_state, event_name):
    logs = []
    if event_name == "Praga dos Gafanhotos":
        world_state.evento_global_ativo = "Praga"
        logs.append("🦗 [EVENTO GLOBAL] A Praga dos Gafanhotos desceu! Nenhuma comida será colhida neste turno.")
    elif event_name == "Inverno Rigoroso":
        world_state.evento_global_ativo = "Inverno"
        logs.append("❄️ [EVENTO GLOBAL] Inverno Rigoroso! Nevascas impedem a movimentação de tropas. Invasões e Expedições falharão.")
    elif event_name == "Rebelião de Escravos":
        logs.append("🔥 [EVENTO GLOBAL] Rebelião de Escravos! O caos tomou as ruas.")
        for f_id, faccao in world_state.faccoes.items():
            if faccao.status == "vivo":
                mortes = int(faccao.populacao * 0.20)
                faccao.populacao -= mortes
                logs.append(f"   -> {faccao.nome} perdeu {mortes} habitantes na rebelião.")
    elif event_name == "Era de Fartura":
        world_state.evento_global_ativo = "Fartura"
        logs.append("🌞 [EVENTO GLOBAL] Uma Era de Fartura abençoa o mundo! Colheitas e bônus de comida serão duplicados.")
    elif event_name == "Febre do Ouro":
        world_state.evento_global_ativo = "Febre Ouro"
        logs.append("✨ [EVENTO GLOBAL] Febre do Ouro! As montanhas e minas renderão o triplo de riquezas neste turno.")
    elif event_name == "Bênção dos Deuses":
        logs.append("👼 [EVENTO GLOBAL] Bênção dos Deuses! Uma luz curativa desceu dos céus.")
        for f_id, faccao in world_state.faccoes.items():
            if faccao.status == "vivo":
                faccao.populacao += 50
                logs.append(f"   -> {faccao.nome} recebeu +50 de População miraculosamente.")
    elif event_name == "Trégua Mundial":
        world_state.evento_global_ativo = "Tregua"
        logs.append("🕊️ [EVENTO GLOBAL] Trégua Mundial Decretada! Sabotagens e Invasões estão magicamente bloqueadas.")
    
    return logs

def apply_god_event(world_state, god_json_str):
    logs = []
    logs.append("\n⚡ [A MÃO DE DEUS INTERVÉM] ⚡")
    try:
        # Clean json backticks
        clean_json = god_json_str.replace("```json", "").replace("```", "").strip()
        commands = json.loads(clean_json)
        if isinstance(commands, dict):
            commands = [commands]
            
        for cmd in commands:
            action = cmd.get("action")
            
            if action == "modify_faction":
                target_id = cmd.get("target") # "azul", "vermelha", "verde"
                attr = cmd.get("attribute") # "populacao", "comida", "ouro", "materiais", "territorios"
                val = cmd.get("value", 0)
                relative = cmd.get("relative", True)
                
                if target_id in world_state.faccoes:
                    faccao = world_state.faccoes[target_id]
                    if hasattr(faccao, attr):
                        old_val = getattr(faccao, attr)
                        if relative:
                            new_val = max(0, old_val + val)
                        else:
                            new_val = max(0, val)
                            
                        setattr(faccao, attr, new_val)
                        sinal = "+" if val > 0 and relative else ""
                        
                        is_good = (val > 0) if relative else (new_val > old_val)
                        verbo = "MILAGROSAMENTE ABENÇOOU" if is_good else "PUNIU CRUELMENTE"
                        logs.append(f"   -> ⚡ [A MÃO DE DEUS INTERVÉM] O Deus {verbo} a facção {faccao.nome}! {attr.title()} alterado de {old_val} para {new_val}.")
            
            elif action == "modify_biome":
                target_id = cmd.get("target")
                new_biome = cmd.get("biome") # "planicie", "floresta", "montanha", "deserto", "terramorta", "gelo"
                
                # Modifica todas as celulas daquela faccao
                modificados = 0
                for y in range(world_state.mapa.size):
                    for x in range(world_state.mapa.size):
                        if world_state.mapa.grid[y][x].owner_id == target_id:
                            world_state.mapa.grid[y][x].set_biome(new_biome)
                            modificados += 1
                
                faccao = world_state.faccoes.get(target_id)
                nome = faccao.nome if faccao else target_id
                
                is_good = new_biome in ["planicie", "floresta", "montanha"]
                verbo = "MILAGROSAMENTE ABENÇOOU" if is_good else "PUNIU CRUELMENTE"
                logs.append(f"   -> ⚡ [A MÃO DE DEUS INTERVÉM] O Deus {verbo} as terras de {nome}: {modificados} províncias foram transformadas permanentemente em {new_biome.upper()}!")
                
    except Exception as e:
        logs.append(f"   -> [FALHA DIVINA] O Agente Divino ficou confuso e não conseguiu processar o milagre: {str(e)}")
        
    return logs

import re

with open("c:/Users/Rians/Documents/Tarefa/MicroBox/engine.py", "r", encoding="utf-8") as f:
    content = f.read()

# Finding the start of the block
start_marker = 'decisao = json.loads(clean_json)\n                acao = decisao.get("acao_declarada", "").upper()'
end_marker = 'logs_turno.append(f"🤔 {faccao.nome} tomou a ação misteriosa: {acao}. Sem efeito prático.")'

start_idx = content.find('decisao = json.loads(clean_json)')
end_idx = content.find(end_marker) + len(end_marker)

if start_idx == -1 or end_idx == -1:
    print("Could not find block")
    exit(1)

old_block = content[start_idx:end_idx]

# Split lines
lines = old_block.split("\n")

new_lines = []
new_lines.append('decisao = json.loads(clean_json)')
new_lines.append('                acoes_raw = decisao.get("acoes_declaradas", [])')
new_lines.append('                if not acoes_raw and "acao_declarada" in decisao:')
new_lines.append('                    acoes_raw = decisao["acao_declarada"]')
new_lines.append('                if isinstance(acoes_raw, str):')
new_lines.append('                    acoes_raw = [acoes_raw]')
new_lines.append('                ')
new_lines.append('                raciocinio = decisao.get("raciocinio", "Sem raciocínio.")')
new_lines.append('                logs_turno.append(f"A facção {faccao.nome} raciocinou: {raciocinio}")')
new_lines.append('                ')
new_lines.append('                for index, acao in enumerate(acoes_raw):')
new_lines.append('                    acao = acao.upper()')
new_lines.append('                    if index == 1:')
new_lines.append('                        if faccao.comida >= 40:')
new_lines.append('                            faccao.comida -= 40')
new_lines.append('                            logs_turno.append(f"⚡ [TURNO DUPLO] {faccao.nome} pagou 40 Comida de Imposto de Exaustão para a ação: {acao}!")')
new_lines.append('                        else:')
new_lines.append('                            logs_turno.append(f"⚠️ [FALHA DE EXAUSTÃO] {faccao.nome} tentou fazer um turno duplo ({acao}), mas não possuía 40 Comida extra.")')
new_lines.append('                            break')

# Now indent lines from index 2 (which is 'raciocinio = ...') to the end by 4 spaces
# Oh wait, lines[0] is 'decisao = ...', lines[1] is 'acao = ...' which we skip.
# Lines 2 is 'raciocinio = ...' which we replaced.
# Lines 3 is 'logs_turno.append...' which we replaced.
# Lines 4 is '                # Extração do alvo, se houver'
# We need to indent from line 4 onwards by 4 spaces

for line in lines[4:]:
    if line.strip() == "":
        new_lines.append("")
    else:
        new_lines.append("    " + line)

new_block = "\n".join(new_lines)
content = content[:start_idx] + new_block + content[end_idx:]

with open("c:/Users/Rians/Documents/Tarefa/MicroBox/engine.py", "w", encoding="utf-8") as f:
    f.write(content)

print("Patch applied!")

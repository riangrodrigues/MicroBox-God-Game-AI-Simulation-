class Faction:
    def __init__(self, id, nome, traco_personalidade, populacao=100, comida=50, ouro=20, materiais=10, territorios=1):
        self.id = id
        self.nome = nome
        self.traco_personalidade = traco_personalidade
        
        self.populacao = populacao
        self.comida = comida
        self.ouro = ouro
        self.materiais = materiais
        self.territorios = territorios
        
        self.status = "vivo"
        self.ultima_acao = None

    def apply_passive_update(self, multiplicador_comida=1.0, multiplicador_mineracao=1.0):
        # A geração agora vem do map.py, que soma os biomas e passa pra cá.
        # Mas o consumo ainda é responsabilidade da própria facção.
        logs_passivos = []
        
        consumo_comida = max(1, self.populacao // 10)
        self.comida -= consumo_comida
        log_consumo = f"[-{consumo_comida} Comida]"

        log_fome = ""
        if self.comida < 0:
            deficit = abs(self.comida)
            mortes = deficit * 2
            self.populacao -= mortes
            self.comida = 0
            log_fome = f" 💀 FOME: [-{mortes} População]"

        if self.populacao <= 0:
            self.populacao = 0
            self.status = "morto"
            logs_passivos.append(f"☠️ [ANARQUIA] Toda a população de {self.nome} foi erradicada!")
            
        # Não logamos a geração aqui, será logada no engine com base nos biomas.
        logs_passivos.append(f"⚙️ [CONSUMO] {self.nome} -> {log_consumo}{log_fome}")
        return logs_passivos


class Cell:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.owner_id = None
        self.biome = "planicie"
        self.emoji = "🟩"
    
    def set_biome(self, biome_type):
        self.biome = biome_type
        if biome_type == "planicie":
            self.emoji = "🟩"
        elif biome_type == "floresta":
            self.emoji = "🌲"
        elif biome_type == "montanha":
            self.emoji = "⛰️"
        elif biome_type == "deserto":
            self.emoji = "🏜️"
        elif biome_type == "terramorta":
            self.emoji = "💀"
        elif biome_type == "gelo":
            self.emoji = "❄️"

    def get_food_modifier(self):
        if self.biome == "floresta": return 2.0
        if self.biome == "deserto": return -1.0
        if self.biome in ["terramorta", "gelo"]: return -999.0 # Zero harvest
        return 1.0 # Planicie e Montanha
        
    def get_material_modifier(self):
        if self.biome == "montanha": return 2.0
        if self.biome == "terramorta": return -999.0
        return 1.0

import random
import math
from models import Cell

class WorldMap:
    def __init__(self, size=10):
        self.size = size
        self.grid = []
        for y in range(size):
            row = []
            for x in range(size):
                row.append(Cell(x, y))
            self.grid.append(row)
            
        self.generate_biomes()

    def generate_biomes(self):
        # 60% planicie, 10% floresta, 10% montanha, 10% deserto, 5% gelo, 5% terramorta
        biomas_opcoes = ["planicie"]*60 + ["floresta"]*10 + ["montanha"]*10 + ["deserto"]*10 + ["gelo"]*5 + ["terramorta"]*5
        for y in range(self.size):
            for x in range(self.size):
                b = random.choice(biomas_opcoes)
                self.grid[y][x].set_biome(b)

    def spawn_factions(self, faction_ids):
        # Retorna um dict maping faction_id -> (x, y) garantindo min_dist=2
        spawns = {}
        for f_id in faction_ids:
            placed = False
            attempts = 0
            while not placed and attempts < 100:
                rx = random.randint(0, self.size - 1)
                ry = random.randint(0, self.size - 1)
                
                # Check distances
                too_close = False
                for ex, ey in spawns.values():
                    dist = math.sqrt((rx - ex)**2 + (ry - ey)**2)
                    if dist < 2.5: # At least 2 spaces away
                        too_close = True
                        break
                
                if not too_close:
                    spawns[f_id] = (rx, ry)
                    self.grid[ry][rx].owner_id = f_id
                    placed = True
                attempts += 1
                
        return spawns

    def get_fronteiras(self):
        # Transforma o Flood Fill antigo. Na verdade, agora a grade É a verdade absoluta.
        # Nós só precisamos iterar a grade e ver quem é vizinho de quem.
        fronteiras = {}
        for y in range(self.size):
            for x in range(self.size):
                meu_id = self.grid[y][x].owner_id
                if meu_id:
                    if meu_id not in fronteiras:
                        fronteiras[meu_id] = set()
                        
                    for dx, dy in [(-1,0), (1,0), (0,-1), (0,1)]:
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < self.size and 0 <= ny < self.size:
                            vizinho_id = self.grid[ny][nx].owner_id
                            if vizinho_id and vizinho_id != meu_id:
                                fronteiras[meu_id].add(vizinho_id)
        return fronteiras

    def expand_territory(self, faction_id):
        # Tenta pegar 1 bloco adjacente vazio
        adjacentes_vazios = []
        for y in range(self.size):
            for x in range(self.size):
                if self.grid[y][x].owner_id == faction_id:
                    for dx, dy in [(-1,0), (1,0), (0,-1), (0,1)]:
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < self.size and 0 <= ny < self.size:
                            if not self.grid[ny][nx].owner_id:
                                adjacentes_vazios.append((nx, ny))
                                
        if adjacentes_vazios:
            # Pega um aleatório para expandir
            ex, ey = random.choice(adjacentes_vazios)
            self.grid[ey][ex].owner_id = faction_id
            return True, self.grid[ey][ex]
        return False, None

    def steal_territory(self, winner_id, loser_id):
        # Transfere um territorio do loser pro winner se fizerem borda
        # Pega todas as bordas entre winner e loser
        bordas = []
        for y in range(self.size):
            for x in range(self.size):
                if self.grid[y][x].owner_id == winner_id:
                    for dx, dy in [(-1,0), (1,0), (0,-1), (0,1)]:
                        nx, ny = x + dx, y + dy
                        if 0 <= nx < self.size and 0 <= ny < self.size:
                            if self.grid[ny][nx].owner_id == loser_id:
                                bordas.append((nx, ny))
        
        if bordas:
            lx, ly = random.choice(bordas)
            self.grid[ly][lx].owner_id = winner_id
            return True, self.grid[ly][lx]
        return False, None

    def get_factions_stats(self):
        # Retorna quantos territorios e os modificadores totais de cada facção
        stats = {}
        for y in range(self.size):
            for x in range(self.size):
                o_id = self.grid[y][x].owner_id
                if o_id:
                    if o_id not in stats:
                        stats[o_id] = {"count": 0, "food_mod": 0, "mat_mod": 0, "ice_count": 0}
                    stats[o_id]["count"] += 1
                    cell = self.grid[y][x]
                    
                    if cell.biome == "gelo":
                        stats[o_id]["ice_count"] += 1
                        
                    f_mod = cell.get_food_modifier()
                    m_mod = cell.get_material_modifier()
                    
                    if f_mod == -999.0:
                        stats[o_id]["food_mod"] -= 5 # penalidade alta
                    else:
                        stats[o_id]["food_mod"] += f_mod
                        
                    if m_mod == -999.0:
                        stats[o_id]["mat_mod"] -= 5
                    else:
                        stats[o_id]["mat_mod"] += m_mod
        return stats

import tkinter as tk
import random

CELL_SIZE = 80
ROWS = 5
COLS = 9

PLANT_TYPES = {
    "Shooter": {"health": 5, "damage": 1, "cooldown": 30, "color": "green", "cost": 50, "range": 5},
    "PeaShooter": {"health": 7, "damage": 2, "cooldown": 60, "color": "lightgreen", "cost": 100, "range": 6},
    "Sunflower": {"health": 5, "damage": 0, "cooldown": 100, "color": "yellow", "cost": 50, "sun_production": 25, "range": 0},
}

ZOMBIE_TYPES = [
    {"health": 10, "speed": 1, "color": "red"},
    {"health": 15, "speed": 0.5, "color": "darkred"},
]

SUN_FALL_INTERVAL = 2000
SUN_VALUE = 25
MAX_ZOMBIE_SPAWN = 50  # Максимальное кол-во зомби за игру

class Sun:
    def __init__(self, canvas, x, y, collect_callback):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.collect_callback = collect_callback
        self.id = canvas.create_oval(x-20, y-20, x+20, y+20, fill="yellow")
        self.text_id = canvas.create_text(x, y, text="+", font=("Arial", 20), fill="orange")
        self.canvas.tag_bind(self.id, "<Button-1>", self.collect)
        self.canvas.tag_bind(self.text_id, "<Button-1>", self.collect)

    def collect(self, event=None):
        self.canvas.delete(self.id)
        self.canvas.delete(self.text_id)
        self.collect_callback()

class Plant:
    def __init__(self, canvas, row, col, plant_type):
        self.canvas = canvas
        self.row = row
        self.col = col
        self.type = plant_type
        data = PLANT_TYPES[plant_type]
        self.health = data["health"]
        self.damage = data.get("damage", 0)
        self.cooldown_time = data.get("cooldown", 0)
        self.cooldown = 0
        self.color = data["color"]
        self.range = data.get("range", 0)
        self.sun_production = data.get("sun_production", 0)
        self.sun_cooldown = 0

        self.id = canvas.create_rectangle(
            col*CELL_SIZE+10, row*CELL_SIZE+10,
            (col+1)*CELL_SIZE-10, (row+1)*CELL_SIZE-10,
            fill=self.color
        )
        self.text_id = canvas.create_text(
            col*CELL_SIZE+CELL_SIZE//2, row*CELL_SIZE+CELL_SIZE//2,
            text=str(self.health), fill="black" if self.color=="yellow" else "white", font=("Arial", 14)
        )

    def shoot(self, zombies):
        if self.damage == 0:
            return []
        self.cooldown -= 1
        if self.cooldown > 0:
            return []
        shots = []
        for zombie in zombies:
            if zombie.row == self.row and (zombie.x // CELL_SIZE) <= self.col + self.range:
                shots.append(zombie)
                break
        self.cooldown = self.cooldown_time
        return shots

    def produce_sun(self):
        if self.sun_production == 0:
            return None
        self.sun_cooldown -= 1
        if self.sun_cooldown > 0:
            return None
        x = self.col*CELL_SIZE + CELL_SIZE//2
        y = self.row*CELL_SIZE + CELL_SIZE//2
        self.sun_cooldown = 150
        return (x, y)

    def hurt(self, damage):
        self.health -= damage
        self.canvas.itemconfig(self.text_id, text=str(self.health))
        if self.health <= 0:
            self.canvas.delete(self.id)
            self.canvas.delete(self.text_id)
            return True
        return False

class Zombie:
    def __init__(self, canvas, row, zombie_type):
        self.canvas = canvas
        self.row = row
        self.x = COLS*CELL_SIZE
        self.y = row*CELL_SIZE
        self.type = zombie_type
        self.health = zombie_type["health"]
        self.speed = zombie_type["speed"]
        self.id = canvas.create_rectangle(self.x-60, self.y+10,
                                          self.x-10, self.y+CELL_SIZE-10,
                                          fill=zombie_type["color"])
        self.text_id = canvas.create_text(self.x-35, self.y+CELL_SIZE//2,
                                          text=str(self.health), fill="white", font=("Arial", 14))
        self.attack_cooldown = 0

    def move(self):
        self.x -= self.speed
        self.canvas.move(self.id, -self.speed, 0)
        self.canvas.move(self.text_id, -self.speed, 0)
        self.col = int(self.x // CELL_SIZE)

    def hurt(self, damage):
        self.health -= damage
        self.canvas.itemconfig(self.text_id, text=str(self.health))
        if self.health <= 0:
            self.canvas.delete(self.id)
            self.canvas.delete(self.text_id)
            return True
        return False

    def attack(self, plant):
        self.attack_cooldown -= 1
        if self.attack_cooldown > 0:
            return False
        dead = plant.hurt(1)
        self.attack_cooldown = 30
        return dead

class Game:
    def __init__(self, root):
        self.root = root
        self.root.title("Зомби против растений")
        self.canvas = tk.Canvas(root, width=COLS*CELL_SIZE, height=ROWS*CELL_SIZE, bg="lightblue")
        self.canvas.pack()

        self.plants = []
        self.zombies = []
        self.suns = []

        self.currency = 150
        self.selected_plant_type = None

        self.setup_ui()
        self.canvas.bind("<Button-1>", self.plant_click)

        self.game_over = False
        self.spawn_counter = 0
        self.sun_spawn_counter = 0
        self.zombie_spawned = 0

        self.update_game()

    def setup_ui(self):
        frame = tk.Frame(self.root)
        frame.pack()
        self.buttons = []
        for plant_type in PLANT_TYPES:
            cost = PLANT_TYPES[plant_type]["cost"]
            btn = tk.Button(frame, text=f"{plant_type} ({cost})", command=lambda t=plant_type: self.select_plant(t))
            btn.pack(side=tk.LEFT, padx=5)
            self.buttons.append(btn)

        self.currency_label = tk.Label(self.root, text=f"Солнце: {self.currency}", font=("Arial", 16))
        self.currency_label.pack()

    def select_plant(self, plant_type):
        if self.currency >= PLANT_TYPES[plant_type]["cost"]:
            self.selected_plant_type = plant_type
            self.root.config(cursor="cross")

    def plant_click(self, event):
        if not self.selected_plant_type:
            return
        col = event.x // CELL_SIZE
        row = event.y // CELL_SIZE
        if col >= COLS or row >= ROWS:
            return
        for plant in self.plants:
            if plant.row == row and plant.col == col:
                return
        cost = PLANT_TYPES[self.selected_plant_type]["cost"]
        if self.currency >= cost:
            new_plant = Plant(self.canvas, row, col, self.selected_plant_type)
            self.plants.append(new_plant)
            self.currency -= cost
            self.update_currency_label()
        self.selected_plant_type = None
        self.root.config(cursor="")

    def spawn_zombie(self):
        if self.zombie_spawned >= MAX_ZOMBIE_SPAWN:
            return
        row = random.randint(0, ROWS-1)
        z_type = random.choice(ZOMBIE_TYPES)
        new_zombie = Zombie(self.canvas, row, z_type)
        self.zombies.append(new_zombie)
        self.zombie_spawned += 1

    def spawn_sun(self):
        if self.game_over:
            return
        x = random.randint(1, COLS-1)*CELL_SIZE + CELL_SIZE//2
        y = random.randint(0, ROWS-1)*CELL_SIZE + CELL_SIZE//2
        s = Sun(self.canvas, x, y, self.collect_sun)
        self.suns.append(s)

    def collect_sun(self):
        self.currency += SUN_VALUE
        self.update_currency_label()

    def update_currency_label(self):
        self.currency_label.config(text=f"Солнце: {self.currency}")

    def update_game(self):
        if self.game_over:
            return
        self.spawn_counter += 1
        self.sun_spawn_counter += 1

        # Спавн зомби пока не достигнут лимит
        if self.spawn_counter > 150:
            self.spawn_zombie()
            self.spawn_counter = 0

        # Спавн солнца
        if self.sun_spawn_counter > 50:
            self.spawn_sun()
            self.sun_spawn_counter = 0

        # Подсолнух производит солнце
        for plant in self.plants:
            if plant.type == "Sunflower":
                sun = plant.produce_sun()
                if sun:
                    s = Sun(self.canvas, sun[0], sun[1], self.collect_sun)
                    self.suns.append(s)

        # Движение и атака зомби
        for zombie in self.zombies[:]:
            attacked_plant = None
            for plant in self.plants:
                if plant.row == zombie.row and abs((plant.col*CELL_SIZE) - zombie.x) < CELL_SIZE:
                    attacked_plant = plant
                    break
            if attacked_plant:
                dead = zombie.attack(attacked_plant)
                if dead:
                    self.plants.remove(attacked_plant)
            else:
                zombie.move()
                if zombie.x < 0:
                    self.game_over = True
                    self.canvas.create_text(COLS*CELL_SIZE//2, ROWS*CELL_SIZE//2,
                                            text="Игра окончена! Зомби победили!",
                                            font=("Arial", 30), fill="red")
                    return
            if zombie.health <= 0:
                self.zombies.remove(zombie)

        # Растения стреляют на дальность
        for plant in self.plants:
            targets = plant.shoot(self.zombies)
            for z in targets:
                died = z.hurt(plant.damage)
                if died and z in self.zombies:
                    self.zombies.remove(z)
                    self.currency += 15
                    self.update_currency_label()

        # Условие победы: все зомби уничтожены и спавн прекращён
        if self.zombie_spawned >= MAX_ZOMBIE_SPAWN and not self.zombies:
            self.game_over = True
            self.canvas.create_text(COLS*CELL_SIZE//2, ROWS*CELL_SIZE//2,
                                    text="Поздравляем! Растения победили!",
                                    font=("Arial", 30), fill="green")
            return

        self.root.after(50, self.update_game)

if __name__ == "__main__":
    root = tk.Tk()
    game = Game(root)
    root.mainloop()

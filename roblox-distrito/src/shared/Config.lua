--!strict
-- Configuración central de Distrito Neón.
-- Todo lo que quieras ajustar (precios, recompensas, posiciones, sonidos) vive aquí.

local Config = {}

Config.GameName = "Distrito Neón"
Config.Version = "1.0.0"

-- ===================== ECONOMÍA =====================
Config.Currency = "Fichas"
Config.StartingCoins = 150
Config.Rewards = {
	BoxingWin = 60,
	BoxingLoss = 15,
	BoxingSparringWin = 30,
	BagHit = 1, -- por golpe al saco (con límite por minuto)
	BagHitsPerMinute = 40,
	ArenaKill = 15,
	ArenaStreakBonus = 10, -- extra cada 3 bajas seguidas
	RangePer100Points = 4,
	RouletteBotEntry = 20,
	RouletteBotWin = 60,
	MagnateWin = 120,
	MagnatePlay = 20,
	SecretFound = 100,
}

-- ===================== MUNDO =====================
-- El mapa se construye por código al iniciar el servidor (carpeta Workspace.Distrito).
Config.Zones = {
	Plaza = {
		Display = "Plaza Central",
		Subtitle = "El corazón del distrito",
		Center = Vector3.new(0, 0, 0),
		Size = Vector3.new(130, 60, 130),
		Color = Color3.fromRGB(255, 206, 84),
		Spawn = Vector3.new(0, 4, 24),
	},
	Gym = {
		Display = "Gimnasio Puño de Hierro",
		Subtitle = "Boxeo · Rings 1v1 · Sacos de entrenamiento",
		Center = Vector3.new(0, 0, -210),
		Size = Vector3.new(120, 60, 100),
		Color = Color3.fromRGB(255, 72, 72),
		Spawn = Vector3.new(0, 4, -150),
	},
	Range = {
		Display = "Zona de Tiro · La Jaula",
		Subtitle = "Galería de tiro y arena todos contra todos",
		Center = Vector3.new(225, 0, 0),
		Size = Vector3.new(160, 60, 170),
		Color = Color3.fromRGB(84, 196, 255),
		Spawn = Vector3.new(150, 4, 0),
	},
	Gallery = {
		Display = "Galería Pincel Hambriento",
		Subtitle = "Pinta, expone y vende tus obras",
		Center = Vector3.new(-215, 0, 0),
		Size = Vector3.new(110, 60, 100),
		Color = Color3.fromRGB(196, 120, 255),
		Spawn = Vector3.new(-150, 4, 0),
	},
	Lounge = {
		Display = "Salón Sereno",
		Subtitle = "Juegos de mesa · Magnate",
		Center = Vector3.new(0, 0, 215),
		Size = Vector3.new(100, 60, 90),
		Color = Color3.fromRGB(120, 230, 160),
		Spawn = Vector3.new(0, 4, 155),
	},
	Basement = {
		Display = "???  El Sótano",
		Subtitle = "Ruleta de Plomo · Nadie habla de este lugar",
		Center = Vector3.new(-215, -200, 0),
		Size = Vector3.new(70, 30, 60),
		Color = Color3.fromRGB(200, 40, 40),
		Spawn = Vector3.new(-215, -196, 20),
		Secret = true,
	},
	Soon = {
		Display = "Próximamente",
		Subtitle = "Nuevas atracciones en construcción",
		Center = Vector3.new(215, 0, -215),
		Size = Vector3.new(110, 60, 110),
		Color = Color3.fromRGB(255, 160, 60),
		Spawn = Vector3.new(170, 4, -170),
	},
}

-- Orden en el menú de viaje.
Config.ZoneOrder = { "Plaza", "Gym", "Range", "Gallery", "Lounge", "Soon", "Basement" }

-- Entrada secreta del sótano (rejilla en el callejón detrás de la galería).
Config.SecretGrate = Vector3.new(-282, 0, 36)

-- ===================== BOXEO =====================
Config.Boxing = {
	MaxHealth = 100,
	MaxStamina = 100,
	StaminaRegen = 20, -- por segundo
	BlockStaminaRegen = 6,
	RoundTime = 90,
	Rounds = 3,
	BetweenRounds = 6,
	CountdownTime = 4,
	MaxKnockdowns = 3,
	Reach = 6.2,
	ComboWindow = 1.1,
	DodgeCooldown = 0.9,
	DodgeIFrames = 0.32,
	PerfectDodgeWindow = 0.2,
	CounterBonus = 0.5,
	BlockDamageMult = 0.2,
	BlockStaminaDrain = 10,
	Punches = {
		Jab = { Damage = 6, Windup = 0.1, Recovery = 0.22, Stamina = 7, Arm = "Left" },
		Cross = { Damage = 10, Windup = 0.17, Recovery = 0.3, Stamina = 11, Arm = "Right" },
		Hook = { Damage = 14, Windup = 0.26, Recovery = 0.38, Stamina = 16, Arm = "Right" },
		Uppercut = { Damage = 19, Windup = 0.36, Recovery = 0.5, Stamina = 22, Arm = "Right" },
	},
	Styles = {
		Fajador = {
			Description = "Golpes pesados, ritmo lento.",
			Damage = 1.18,
			Speed = 0.9,
			Stamina = 1.0,
			Counter = 1.0,
			Block = 1.0,
		},
		Estilista = {
			Description = "Rápido y ágil, menos pegada.",
			Damage = 0.92,
			Speed = 1.18,
			Stamina = 0.85,
			Counter = 1.0,
			Block = 1.0,
		},
		Contragolpe = {
			Description = "Castiga los errores: contras y guardia firme.",
			Damage = 1.0,
			Speed = 1.0,
			Stamina = 1.0,
			Counter = 2.0,
			Block = 0.6,
		},
	},
	StyleOrder = { "Fajador", "Estilista", "Contragolpe" },
	MashToRise = { 12, 20, 30 }, -- pulsaciones para levantarse en cada caída
	RiseHealth = { 40, 25, 12 },
	CountSeconds = 10,
}

-- ===================== ARMAS / ZONA DE TIRO =====================
Config.Weapons = {
	Pistola = {
		Display = "Pistola Vector",
		Damage = 24,
		HeadMult = 2,
		FireRate = 0.22,
		Auto = false,
		Mag = 12,
		Reload = 1.3,
		Spread = 0.6,
		Range = 400,
		Pellets = 1,
		Color = Color3.fromRGB(84, 196, 255),
	},
	Subfusil = {
		Display = "Subfusil Ráfaga",
		Damage = 13,
		HeadMult = 1.6,
		FireRate = 0.085,
		Auto = true,
		Mag = 30,
		Reload = 1.8,
		Spread = 2.2,
		Range = 300,
		Pellets = 1,
		Color = Color3.fromRGB(255, 120, 210),
	},
	Escopeta = {
		Display = "Escopeta Trueno",
		Damage = 9,
		HeadMult = 1.3,
		FireRate = 0.8,
		Auto = false,
		Mag = 6,
		Reload = 2.2,
		Spread = 6,
		Range = 120,
		Pellets = 8,
		Color = Color3.fromRGB(255, 176, 60),
	},
	Rifle = {
		Display = "Rifle Halcón",
		Damage = 68,
		HeadMult = 1.8,
		FireRate = 1.1,
		Auto = false,
		Mag = 5,
		Reload = 2.6,
		Spread = 0.05,
		Range = 900,
		Pellets = 1,
		Scope = true,
		Color = Color3.fromRGB(140, 255, 140),
	},
}
Config.WeaponOrder = { "Pistola", "Subfusil", "Escopeta", "Rifle" }
Config.ArenaRespawnProtection = 2.5
Config.RangeChallengeTime = 30

-- ===================== GALERÍA =====================
Config.Gallery = {
	CanvasSize = 32,
	SlotsPerBooth = 3,
	Booths = 8,
	MaxPrice = 5000,
	MaxCollection = 24,
	TipAmounts = { 5, 25, 100 },
}

-- ===================== RULETA DE PLOMO (sótano) =====================
Config.Roulette = {
	Rounds = 3,
	LivesPerRound = { 2, 3, 4 },
	ItemsPerLoad = { 1, 2, 3 },
	MaxItems = 6,
	TurnTime = 35,
	Wagers = { 0, 25, 100 },
}

-- ===================== MAGNATE (juego de mesa) =====================
Config.Magnate = {
	StartMoney = 1500,
	SalaryOnStart = 200,
	JailFine = 50,
	TurnTime = 40,
	MaxPlayers = 4,
}

-- ===================== SONIDOS =====================
-- Pon aquí IDs de audio de tu inventario o del Creator Store (rbxassetid://...).
-- Si un ID está vacío, el juego simplemente no reproduce ese sonido.
Config.Sounds = {
	Punch = "",
	PunchHeavy = "",
	Block = "",
	Bell = "",
	Crowd = "",
	Gunshot = "",
	ShotgunShot = "",
	Reload = "",
	HitMarker = "",
	Shotgun = "",
	ShellClick = "",
	Coins = "",
	Dice = "",
	UIClick = "",
	Music = {
		Plaza = "",
		Gym = "",
		Range = "",
		Gallery = "",
		Lounge = "",
		Basement = "",
	},
}

return Config

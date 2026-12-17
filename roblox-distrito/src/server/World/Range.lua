--!strict
-- Zona de Tiro: galería de tiro con carriles y la arena "La Jaula".

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)
local Build = require(script.Parent.Build)

local Range = {}

export type LaneInfo = {
	Index: number,
	Station: CFrame,
	Prompt: ProximityPrompt,
	Z: number,
	MinX: number,
	MaxX: number,
	Board: TextLabel,
}

export type ArenaInfo = {
	Spawns: { CFrame },
	EnterPrompt: ProximityPrompt,
	ExitPrompt: ProximityPrompt,
	Outside: CFrame,
	Min: Vector3,
	Max: Vector3,
}

export type RangeInfo = {
	Lanes: { LaneInfo },
	Arena: ArenaInfo,
	Targets: Folder,
}

local CONCRETE = Color3.fromRGB(110, 108, 112)

local function container(parent: Instance, cf: CFrame, color: Color3)
	local m = Build.Model("Container", parent)
	Build.Part({ Name = "Body", Size = Vector3.new(8, 8.5, 20), CFrame = cf * CFrame.new(0, 4.25, 0), Color = color, Material = Enum.Material.CorrodedMetal, Parent = m })
	for i = -4, 4 do
		Build.Part({ Name = "Rib", Size = Vector3.new(8.3, 8.2, 0.3), CFrame = cf * CFrame.new(0, 4.25, i * 2.2), Color = color:Lerp(Color3.new(0, 0, 0), 0.25), Material = Enum.Material.Metal, Parent = m })
	end
end

local function crate(parent: Instance, pos: Vector3, s: number)
	Build.Part({ Name = "Crate", Size = Vector3.new(s, s, s), Position = pos + Vector3.new(0, s / 2, 0), Color = Color3.fromRGB(150, 110, 64), Material = Enum.Material.WoodPlanks, Parent = parent })
end

function Range.Build(root: Instance): RangeInfo
	local zone = Config.Zones.Range
	local c = zone.Center
	local folder = Build.Folder("Range", root)
	local targets = Build.Folder("Targets", folder)

	Build.Part({ Name = "Floor", Size = Vector3.new(160, 1, 170), Position = c + Vector3.new(0, 0.5, 0), Color = CONCRETE, Material = Enum.Material.Concrete, Parent = folder })

	-- ===== Galería de tiro (mitad norte) =====
	local lanes: { LaneInfo } = {}
	local firingX = c.X - 57
	local backX = c.X + 76
	Build.Part({ Name = "Berm", Size = Vector3.new(4, 24, 74), Position = Vector3.new(backX, 12, c.Z - 47), Color = Color3.fromRGB(80, 70, 60), Material = Enum.Material.Sand, Parent = folder })
	Build.Part({ Name = "RangeRoof", Size = Vector3.new(26, 1, 74), Position = Vector3.new(firingX - 6, 14, c.Z - 47), Color = Color3.fromRGB(40, 40, 46), Material = Enum.Material.Metal, Parent = folder })
	for _, z in { c.Z - 84, c.Z - 10 } do
		Build.Part({ Name = "RangeSideWall", Size = Vector3.new(backX - firingX + 22, 10, 2), Position = Vector3.new((backX + firingX - 20) / 2, 5, z), Color = Color3.fromRGB(70, 70, 76), Material = Enum.Material.Concrete, Parent = folder })
	end
	Build.Part({ Name = "Counter", Size = Vector3.new(2, 3.6, 72), Position = Vector3.new(firingX, 2.8, c.Z - 47), Color = Color3.fromRGB(46, 40, 36), Material = Enum.Material.Wood, Parent = folder })
	for i = 1, 6 do
		local z = c.Z - 82 + (i - 1) * 12 + 6
		-- divisores
		Build.Part({ Name = "Divider", Size = Vector3.new(30, 6, 0.6), Position = Vector3.new(firingX + 15, 4, z - 6), Color = Color3.fromRGB(60, 60, 66), Material = Enum.Material.Concrete, Parent = folder })
		local station = CFrame.lookAt(Vector3.new(firingX - 4, 4, z), Vector3.new(firingX + 10, 4, z))
		local post = Build.Part({ Name = "LaneTerminal", Size = Vector3.new(1.4, 2, 3), Position = Vector3.new(firingX - 0.2, 5.6, z + 3), Color = Color3.fromRGB(24, 24, 30), Material = Enum.Material.SmoothPlastic, Parent = folder })
		local prompt = Build.Prompt(post, "Desafío de tiro", "Carril " .. i, 0, 8)
		local numPart = Build.Part({ Name = "LaneNumber", Size = Vector3.new(6, 3, 0.4), CFrame = CFrame.lookAt(Vector3.new(firingX - 1, 11, z), Vector3.new(firingX - 10, 11, z)), Color = Color3.fromRGB(16, 16, 20), Parent = folder })
		local g = Build.Sign({ Part = numPart, Text = "CARRIL " .. i, TextColor = zone.Color, Glow = true })
		local lbl = g:FindFirstChildOfClass("TextLabel") :: TextLabel
		-- marcas de distancia
		for d = 1, 3 do
			local mark = Build.Part({ Name = "DistMark", Size = Vector3.new(0.4, 0.05, 10), Position = Vector3.new(firingX + d * 30, 1.03, z), Color = Color3.fromRGB(255, 220, 80), Material = Enum.Material.Neon, CanCollide = false, Parent = folder })
			mark.CastShadow = false
		end
		table.insert(lanes, { Index = i, Station = station, Prompt = prompt, Z = z, MinX = firingX + 24, MaxX = backX - 6, Board = lbl })
	end
	local rangeLight = Build.Part({ Name = "RangeLight", Size = Vector3.new(1, 0.4, 70), Position = Vector3.new(firingX - 2, 13.3, c.Z - 47), Color = Color3.fromRGB(255, 255, 240), Material = Enum.Material.Neon, CanCollide = false, Parent = folder })
	Build.Light(rangeLight, Color3.fromRGB(255, 250, 230), 30, 1.5)
	for i = 0, 3 do
		local flood = Build.Part({ Name = "Flood", Size = Vector3.new(2, 1, 2), Position = Vector3.new(firingX + 30 + i * 22, 18, c.Z - 47), Color = Color3.fromRGB(255, 255, 230), Material = Enum.Material.Neon, CanCollide = false, Parent = folder })
		local s = Instance.new("SpotLight")
		s.Face = Enum.NormalId.Bottom
		s.Angle = 100
		s.Range = 40
		s.Brightness = 2
		s.Parent = flood
	end
	Build.NeonSign("GALERÍA DE TIRO", CFrame.lookAt(Vector3.new(firingX - 19, 16.5, c.Z - 47), Vector3.new(firingX - 40, 16.5, c.Z - 47)), Vector3.new(26, 4, 0.5), zone.Color, folder)

	-- ===== Arena "La Jaula" (mitad sur) =====
	local aMin = Vector3.new(c.X - 62, 1, c.Z + 10)
	local aMax = Vector3.new(c.X + 76, 26, c.Z + 82)
	local aCenter = (aMin + aMax) / 2
	local aSize = aMax - aMin
	local arena = Build.Folder("LaJaula", folder)
	Build.Part({ Name = "ArenaFloor", Size = Vector3.new(aSize.X, 0.3, aSize.Z), Position = Vector3.new(aCenter.X, 1.15, aCenter.Z), Color = Color3.fromRGB(60, 62, 70), Material = Enum.Material.DiamondPlate, Parent = arena })
	local gateZ = aCenter.Z
	local function cageWall(size: Vector3, pos: Vector3)
		Build.Part({ Name = "CageBase", Size = Vector3.new(size.X, 5, size.Z), Position = Vector3.new(pos.X, 3.5, pos.Z), Color = Color3.fromRGB(40, 40, 46), Material = Enum.Material.Metal, Parent = arena })
		local glass = Build.Part({ Name = "CageMesh", Size = Vector3.new(size.X, aSize.Y - 5, size.Z), Position = Vector3.new(pos.X, 6 + (aSize.Y - 5) / 2, pos.Z), Color = Color3.fromRGB(120, 200, 255), Material = Enum.Material.ForceField, Transparency = 0.35, Parent = arena })
		glass.CastShadow = false
	end
	cageWall(Vector3.new(aSize.X, 0, 1), Vector3.new(aCenter.X, 0, aMin.Z))
	cageWall(Vector3.new(aSize.X, 0, 1), Vector3.new(aCenter.X, 0, aMax.Z))
	cageWall(Vector3.new(1, 0, aSize.Z), Vector3.new(aMax.X, 0, aCenter.Z))
	cageWall(Vector3.new(1, 0, aSize.Z), Vector3.new(aMin.X, 0, aCenter.Z))
	Build.Part({ Name = "CageRoof", Size = Vector3.new(aSize.X, 1, aSize.Z), Position = Vector3.new(aCenter.X, aMax.Y + 1.5, aCenter.Z), Transparency = 1, Parent = arena })
	-- coberturas
	container(arena, CFrame.new(aCenter.X - 30, 1.3, aCenter.Z - 12), Color3.fromRGB(180, 60, 50))
	container(arena, CFrame.new(aCenter.X + 30, 1.3, aCenter.Z + 12), Color3.fromRGB(50, 110, 170))
	container(arena, CFrame.new(aCenter.X, 1.3, aCenter.Z) * CFrame.Angles(0, math.rad(90), 0), Color3.fromRGB(60, 150, 80))
	-- plataforma central sobre el contenedor (rampa)
	Build.Part({ Name = "Ramp", Size = Vector3.new(6, 1, 18), CFrame = CFrame.new(aCenter.X - 2, 5.4, aCenter.Z + 12) * CFrame.Angles(math.rad(-28), 0, 0), Color = Color3.fromRGB(90, 90, 96), Material = Enum.Material.DiamondPlate, Parent = arena })
	for _, p in { Vector3.new(-48, 0, 20), Vector3.new(-14, 0, -26), Vector3.new(16, 0, -20), Vector3.new(50, 0, -18), Vector3.new(46, 0, 26), Vector3.new(-40, 0, 28), Vector3.new(4, 0, 28), Vector3.new(-56, 0, -26) } do
		crate(arena, Vector3.new(aCenter.X, 1.3, aCenter.Z) + p, 4)
		crate(arena, Vector3.new(aCenter.X, 1.3, aCenter.Z) + p + Vector3.new(4, 0, 0), 4)
		crate(arena, Vector3.new(aCenter.X, 5.3, aCenter.Z) + p + Vector3.new(2, 0, 0), 4)
	end
	for _, x in { -20, 20 } do
		Build.Part({ Name = "LowWall", Size = Vector3.new(12, 4, 1.2), Position = Vector3.new(aCenter.X + x, 3.3, aCenter.Z + (if x > 0 then -22 else 22)), Color = Color3.fromRGB(120, 120, 126), Material = Enum.Material.Concrete, Parent = arena })
	end
	-- luces de la jaula
	for i = 0, 3 do
		local l = Build.Part({ Name = "CageLight", Size = Vector3.new(aSize.X - 4, 0.4, 0.8), Position = Vector3.new(aCenter.X, aMax.Y - 1, aMin.Z + 10 + i * 17), Color = Color3.fromRGB(140, 220, 255), Material = Enum.Material.Neon, CanCollide = false, Parent = arena })
		l.CastShadow = false
		Build.Light(l, Color3.fromRGB(160, 220, 255), 30, 1)
	end

	-- spawns dentro de la arena
	local spawns: { CFrame } = {}
	local spawnOffsets = {
		Vector3.new(-56, 0, -30), Vector3.new(-56, 0, 30), Vector3.new(66, 0, -30), Vector3.new(66, 0, 30),
		Vector3.new(0, 0, -30), Vector3.new(0, 0, 32), Vector3.new(-30, 0, 4), Vector3.new(36, 0, -4),
	}
	for _, o in spawnOffsets do
		local p = Vector3.new(aCenter.X, 5, aCenter.Z) + o
		table.insert(spawns, CFrame.lookAt(p, Vector3.new(aCenter.X, 5, aCenter.Z)))
	end

	-- puerta de entrada (pared oeste)
	local gate = Build.Part({ Name = "Gate", Size = Vector3.new(1.4, 10, 10), Position = Vector3.new(aMin.X - 1.2, 6, gateZ), Color = Color3.fromRGB(255, 200, 40), Material = Enum.Material.DiamondPlate, Parent = arena })
	local enterPrompt = Build.Prompt(gate, "Entrar a La Jaula", "Arena PvP", 0.3, 10)
	local exitPart = Build.Part({ Name = "ExitTerminal", Size = Vector3.new(2, 5, 2), Position = Vector3.new(aMin.X + 3, 3.8, gateZ + 8), Color = Color3.fromRGB(255, 80, 80), Material = Enum.Material.Neon, Parent = arena })
	local exitPrompt = Build.Prompt(exitPart, "Salir de La Jaula", "Salida", 0.6, 8)
	Build.NeonSign("LA JAULA", CFrame.lookAt(Vector3.new(aMin.X - 1.4, 17, gateZ), Vector3.new(aMin.X - 20, 17, gateZ)), Vector3.new(22, 5, 0.5), Color3.fromRGB(255, 80, 120), folder)
	local rules = Build.Part({ Name = "Rules", Size = Vector3.new(14, 4, 0.4), CFrame = CFrame.lookAt(Vector3.new(aMin.X - 1.4, 13, gateZ), Vector3.new(aMin.X - 20, 13, gateZ)), Color = Color3.fromRGB(16, 16, 20), Parent = folder })
	Build.Sign({ Part = rules, Text = "TODOS CONTRA TODOS · +15 FICHAS POR BAJA", TextColor = Color3.fromRGB(255, 220, 220), Glow = true })

	return {
		Lanes = lanes,
		Targets = targets,
		Arena = {
			Spawns = spawns,
			EnterPrompt = enterPrompt,
			ExitPrompt = exitPrompt,
			Outside = CFrame.lookAt(Vector3.new(aMin.X - 10, 4, gateZ), Vector3.new(aMin.X - 30, 4, gateZ)),
			Min = aMin,
			Max = aMax,
		},
	}
end

return Range

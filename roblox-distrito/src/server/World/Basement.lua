--!strict
-- El Sótano: sala secreta bajo la galería con dos mesas de Ruleta de Plomo.

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)
local Build = require(script.Parent.Build)

local Basement = {}

export type TableInfo = {
	Index: number,
	Center: Vector3, -- superficie de la mesa
	Seats: { Seat }, -- [1] = lado A, [2] = lado B
	Prompts: { ProximityPrompt },
	Cameras: { CFrame },
	Shotgun: Model,
	Dealer: Model,
	DealerSpot: CFrame,
	Sign: TextLabel,
}

export type BasementInfo = {
	Tables: { TableInfo },
	ExitPrompt: ProximityPrompt,
	Arrival: CFrame,
}

local function shotgun(parent: Instance, cf: CFrame): Model
	local m = Build.Model("Escopeta", parent)
	local wood = Color3.fromRGB(110, 64, 36)
	local metal = Color3.fromRGB(46, 46, 52)
	local receiver = Build.Part({ Name = "Receiver", Size = Vector3.new(0.5, 0.55, 1.6), CFrame = cf, Color = metal, Material = Enum.Material.Metal, CanCollide = false, Parent = m })
	Build.Part({ Name = "Stock", Size = Vector3.new(0.45, 0.6, 2), CFrame = cf * CFrame.new(0, -0.12, 1.7) * CFrame.Angles(math.rad(-6), 0, 0), Color = wood, Material = Enum.Material.Wood, CanCollide = false, Parent = m })
	for _, x in { -0.13, 0.13 } do
		Build.Part({ Name = "Barrel", Shape = Enum.PartType.Cylinder, Size = Vector3.new(3.4, 0.26, 0.26), CFrame = cf * CFrame.new(x, 0.08, -2.4) * CFrame.Angles(0, math.rad(90), 0), Color = metal, Material = Enum.Material.Metal, CanCollide = false, Parent = m })
	end
	Build.Part({ Name = "Pump", Size = Vector3.new(0.42, 0.34, 1.2), CFrame = cf * CFrame.new(0, -0.2, -1.8), Color = wood, Material = Enum.Material.Wood, CanCollide = false, Parent = m })
	local muzzle = Build.Part({ Name = "Muzzle", Size = Vector3.new(0.2, 0.2, 0.2), CFrame = cf * CFrame.new(0, 0.08, -4.15), Transparency = 1, CanCollide = false, Parent = m })
	local flash = Instance.new("PointLight")
	flash.Name = "Flash"
	flash.Color = Color3.fromRGB(255, 200, 120)
	flash.Range = 18
	flash.Brightness = 0
	flash.Parent = muzzle
	m.PrimaryPart = receiver
	return m
end

local function dealer(parent: Instance, cf: CFrame): Model
	-- "El Tasador": figura alta con máscara de porcelana y traje oscuro (decorativo)
	local m = Build.Model("ElTasador", parent)
	local suit = Color3.fromRGB(26, 24, 30)
	local body = Build.Part({ Name = "Torso", Size = Vector3.new(3, 3.4, 1.6), CFrame = cf * CFrame.new(0, 4.6, 0), Color = suit, Material = Enum.Material.Fabric, CanCollide = false, Parent = m })
	Build.Part({ Name = "Head", Size = Vector3.new(1.8, 2.2, 1.8), CFrame = cf * CFrame.new(0, 7.3, 0), Color = Color3.fromRGB(20, 18, 22), Material = Enum.Material.Fabric, CanCollide = false, Parent = m })
	local mask = Build.Part({ Name = "Mask", Size = Vector3.new(1.5, 1.9, 0.3), CFrame = cf * CFrame.new(0, 7.3, -0.9), Color = Color3.fromRGB(236, 232, 224), Material = Enum.Material.Marble, CanCollide = false, Parent = m })
	for _, x in { -0.35, 0.35 } do
		local eye = Build.Part({ Name = "Eye", Size = Vector3.new(0.3, 0.16, 0.1), CFrame = mask.CFrame * CFrame.new(x, 0.25, -0.17), Color = Color3.fromRGB(255, 40, 40), Material = Enum.Material.Neon, CanCollide = false, Parent = m })
		eye.CastShadow = false
	end
	Build.Part({ Name = "Smile", Size = Vector3.new(0.7, 0.08, 0.1), CFrame = mask.CFrame * CFrame.new(0, -0.45, -0.17), Color = Color3.fromRGB(30, 30, 30), CanCollide = false, Parent = m })
	Build.Part({ Name = "Hat", Size = Vector3.new(2.6, 0.2, 2.6), CFrame = cf * CFrame.new(0, 8.5, 0), Color = Color3.fromRGB(14, 14, 16), CanCollide = false, Parent = m })
	Build.Part({ Name = "HatTop", Size = Vector3.new(1.8, 1.4, 1.8), CFrame = cf * CFrame.new(0, 9.3, 0), Color = Color3.fromRGB(14, 14, 16), CanCollide = false, Parent = m })
	for _, x in { -1.9, 1.9 } do
		Build.Part({ Name = "Arm", Size = Vector3.new(0.8, 3.2, 0.8), CFrame = cf * CFrame.new(x, 4.2, -0.8) * CFrame.Angles(math.rad(55), 0, 0), Color = suit, Material = Enum.Material.Fabric, CanCollide = false, Parent = m })
		Build.Part({ Name = "Hand", Size = Vector3.new(0.7, 0.7, 0.7), CFrame = cf * CFrame.new(x, 3.5, -2.1), Color = Color3.fromRGB(236, 232, 224), Material = Enum.Material.Marble, CanCollide = false, Parent = m })
	end
	m.PrimaryPart = body
	return m
end

function Basement.Build(root: Instance): BasementInfo
	local zone = Config.Zones.Basement
	local c = zone.Center
	local folder = Build.Folder("Basement", root)
	local floorY = c.Y + 1
	Build.Room({
		Center = c,
		Size = Vector3.new(66, 18, 56),
		Wall = 3,
		WallColor = Color3.fromRGB(58, 56, 54),
		WallMaterial = Enum.Material.Concrete,
		FloorColor = Color3.fromRGB(46, 44, 42),
		FloorMaterial = Enum.Material.Concrete,
		RoofColor = Color3.fromRGB(30, 28, 28),
		DoorSide = "None",
		Parent = folder,
	})
	-- Atmósfera: tuberías, cajas, cadena, charcos
	for i = 0, 5 do
		Build.Part({ Name = "Pipe", Shape = Enum.PartType.Cylinder, Size = Vector3.new(66, 0.8, 0.8), CFrame = CFrame.new(c.X, floorY + 16 - (i % 2) * 1.3, c.Z - 20 + i * 8), Color = Color3.fromRGB(90, 70, 56), Material = Enum.Material.CorrodedMetal, Parent = folder })
	end
	for _, p in { Vector3.new(-28, 0, -22), Vector3.new(-24, 0, -24), Vector3.new(27, 0, 20), Vector3.new(28, 0, -22) } do
		Build.Part({ Name = "Crate", Size = Vector3.new(4, 4, 4), Position = Vector3.new(c.X, floorY + 2, c.Z) + p, Color = Color3.fromRGB(90, 66, 44), Material = Enum.Material.WoodPlanks, Parent = folder })
	end
	local puddle = Build.Part({ Name = "Puddle", Shape = Enum.PartType.Cylinder, Size = Vector3.new(0.05, 8, 5), CFrame = CFrame.new(c.X + 10, floorY + 0.03, c.Z + 14) * CFrame.Angles(0, 0, math.rad(90)), Color = Color3.fromRGB(30, 30, 34), Material = Enum.Material.Glass, Reflectance = 0.4, CanCollide = false, Parent = folder })
	puddle.CastShadow = false
	local board = Build.Part({ Name = "RulesBoard", Size = Vector3.new(16, 8, 0.4), CFrame = CFrame.lookAt(Vector3.new(c.X - 20, floorY + 8, c.Z - 27.6), Vector3.new(c.X - 20, floorY + 8, c.Z)), Color = Color3.fromRGB(28, 40, 32), Material = Enum.Material.Slate, Parent = folder })
	Build.Sign({
		Part = board,
		Text = "RULETA DE PLOMO\n🔴 real · 🔵 fogueo\nDispárate con fogueo = repites turno\nUsa objetos antes de disparar",
		TextColor = Color3.fromRGB(230, 230, 220),
		Font = Enum.Font.PermanentMarker,
	})
	local scrawl = Build.Part({ Name = "Scrawl", Size = Vector3.new(14, 4, 0.2), CFrame = CFrame.lookAt(Vector3.new(c.X + 22, floorY + 9, c.Z - 27.7), Vector3.new(c.X + 22, floorY + 9, c.Z)), Color = Color3.fromRGB(58, 56, 54), Material = Enum.Material.Concrete, Parent = folder })
	Build.Sign({ Part = scrawl, Text = "LA CASA SIEMPRE COBRA", TextColor = Color3.fromRGB(170, 20, 30), Font = Enum.Font.PermanentMarker })

	local tables: { TableInfo } = {}
	for i, ox in { -14, 14 } do
		local tc = Vector3.new(c.X + ox, floorY, c.Z - 4)
		local top = tc.Y + 3.4
		Build.Part({ Name = "TableTop", Size = Vector3.new(9, 0.5, 6), Position = Vector3.new(tc.X, top - 0.25, tc.Z), Color = Color3.fromRGB(40, 70, 50), Material = Enum.Material.Fabric, Parent = folder })
		Build.Part({ Name = "TableEdge", Size = Vector3.new(9.6, 0.4, 6.6), Position = Vector3.new(tc.X, top - 0.6, tc.Z), Color = Color3.fromRGB(60, 36, 24), Material = Enum.Material.Wood, Parent = folder })
		for _, lx in { -4, 4 } do
			for _, lz in { -2.6, 2.6 } do
				Build.Part({ Name = "Leg", Size = Vector3.new(0.5, 2.9, 0.5), Position = Vector3.new(tc.X + lx, tc.Y + 1.45, tc.Z + lz), Color = Color3.fromRGB(50, 30, 20), Material = Enum.Material.Wood, Parent = folder })
			end
		end
		local seats: { Seat } = {}
		local prompts: { ProximityPrompt } = {}
		local cams: { CFrame } = {}
		for s, dz in { 5.2, -5.2 } do
			local pos = Vector3.new(tc.X, tc.Y, tc.Z + dz)
			local cf = CFrame.lookAt(pos, Vector3.new(tc.X, tc.Y, tc.Z))
			local seat = Instance.new("Seat")
			seat.Name = "RouletteSeat" .. s
			seat.Anchored = true
			seat.Size = Vector3.new(2.6, 0.6, 2.6)
			seat.CFrame = cf * CFrame.new(0, 2, 0)
			seat.Color = Color3.fromRGB(80, 30, 30)
			seat.Material = Enum.Material.Leather
			seat.Parent = folder
			Build.Part({ Name = "ChairBack", Size = Vector3.new(2.6, 3.6, 0.4), CFrame = cf * CFrame.new(0, 3.9, 1.2), Color = Color3.fromRGB(50, 30, 20), Material = Enum.Material.Wood, Parent = folder })
			Build.Part({ Name = "ChairLeg", Size = Vector3.new(2, 1.7, 2), CFrame = cf * CFrame.new(0, 0.85, 0), Color = Color3.fromRGB(50, 30, 20), Material = Enum.Material.Wood, Parent = folder })
			local prompt = Build.Prompt(seat, "Sentarse", "Mesa " .. i, 0.5, 7)
			table.insert(seats, seat)
			table.insert(prompts, prompt)
			local camPos = pos + Vector3.new(0, 7.2, 0) + (pos - tc).Unit * 1.6
			table.insert(cams, CFrame.lookAt(camPos, Vector3.new(tc.X, top + 0.5, tc.Z) - (pos - tc).Unit * 1.4))
		end
		local gun = shotgun(folder, CFrame.new(tc.X, top + 0.35, tc.Z) * CFrame.Angles(0, math.rad(90), 0) * CFrame.Angles(0, 0, math.rad(90)))
		gun.Name = "Escopeta" .. i
		local dealerSpot = CFrame.lookAt(Vector3.new(tc.X, tc.Y, tc.Z - 5.8), Vector3.new(tc.X, tc.Y, tc.Z))
		local d = dealer(folder, dealerSpot)
		d.Name = "ElTasador" .. i
		-- oculto hasta que haya partida contra la casa
		d:PivotTo(dealerSpot - Vector3.new(0, 60, 0))

		local lamp = Build.Part({ Name = "HangingLamp", Shape = Enum.PartType.Ball, Size = Vector3.new(1.2, 1.2, 1.2), Position = Vector3.new(tc.X, top + 7, tc.Z), Color = Color3.fromRGB(255, 220, 160), Material = Enum.Material.Neon, CanCollide = false, Parent = folder })
		Build.Part({ Name = "LampCord", Size = Vector3.new(0.1, 7, 0.1), Position = Vector3.new(tc.X, top + 10.8, tc.Z), Color = Color3.fromRGB(10, 10, 10), CanCollide = false, Parent = folder })
		local spot = Instance.new("SpotLight")
		spot.Face = Enum.NormalId.Bottom
		spot.Angle = 80
		spot.Range = 16
		spot.Brightness = 3
		spot.Color = Color3.fromRGB(255, 210, 150)
		spot.Shadows = true
		spot.Parent = lamp
		lamp:SetAttribute("Flicker", true)

		local signPart = Build.Part({ Name = "TableSign", Size = Vector3.new(6, 1.6, 0.3), CFrame = CFrame.lookAt(Vector3.new(tc.X, top + 4.6, tc.Z + 3.6), Vector3.new(tc.X, top + 4.6, tc.Z + 10)), Color = Color3.fromRGB(14, 10, 10), CanCollide = false, Parent = folder })
		local sg = Build.Sign({ Part = signPart, Text = "MESA " .. i .. " · LIBRE", TextColor = Color3.fromRGB(255, 80, 80), Glow = true, Font = Enum.Font.GothamBold })
		local signLabel = sg:FindFirstChildOfClass("TextLabel") :: TextLabel

		table.insert(tables, {
			Index = i,
			Center = Vector3.new(tc.X, top, tc.Z),
			Seats = seats,
			Prompts = prompts,
			Cameras = cams,
			Shotgun = gun,
			Dealer = d,
			DealerSpot = dealerSpot,
			Sign = signLabel,
		})
	end

	local red = Build.Part({ Name = "RedBulb", Size = Vector3.new(0.6, 0.6, 0.6), Position = Vector3.new(c.X, floorY + 15, c.Z + 22), Color = Color3.fromRGB(255, 30, 30), Material = Enum.Material.Neon, CanCollide = false, Parent = folder })
	Build.Light(red, Color3.fromRGB(255, 40, 40), 30, 1)

	-- escalera de salida
	for s = 0, 5 do
		Build.Part({ Name = "Stair", Size = Vector3.new(8, 1, 2.2), Position = Vector3.new(c.X - 26, floorY + 0.5 + s, c.Z + 24 - s * 2.2), Color = Color3.fromRGB(70, 66, 62), Material = Enum.Material.Concrete, Parent = folder })
	end
	local door = Build.Part({ Name = "ExitDoor", Size = Vector3.new(6, 9, 0.6), Position = Vector3.new(c.X - 26, floorY + 10.5, c.Z + 11.4), Color = Color3.fromRGB(80, 50, 40), Material = Enum.Material.Wood, Parent = folder })
	local exitPrompt = Build.Prompt(door, "Subir a la calle", "Puerta oxidada", 0.6, 9)

	return {
		Tables = tables,
		ExitPrompt = exitPrompt,
		Arrival = CFrame.lookAt(zone.Spawn, Vector3.new(c.X, zone.Spawn.Y, c.Z - 10)),
	}
end

return Basement

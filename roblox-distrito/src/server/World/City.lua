--!strict
-- Ciudad base: suelo, calles, plaza, edificios de relleno, alumbrado, iluminación y lote "Próximamente".

local Lighting = game:GetService("Lighting")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)
local Build = require(script.Parent.Build)

local City = {}

local ASPHALT = Color3.fromRGB(38, 38, 44)
local SIDEWALK = Color3.fromRGB(120, 118, 125)
local NEONS = {
	Color3.fromRGB(255, 72, 160),
	Color3.fromRGB(84, 196, 255),
	Color3.fromRGB(255, 206, 84),
	Color3.fromRGB(150, 110, 255),
	Color3.fromRGB(90, 255, 170),
}

local streetLights: { PointLight } = {}
local windowLights: { BasePart } = {}

local function setupLighting()
	Lighting.ClockTime = 18.6
	Lighting.Brightness = 2.2
	Lighting.Ambient = Color3.fromRGB(40, 36, 60)
	Lighting.OutdoorAmbient = Color3.fromRGB(90, 84, 120)
	Lighting.EnvironmentDiffuseScale = 0.6
	Lighting.EnvironmentSpecularScale = 0.8
	Lighting.GlobalShadows = true
	Lighting.ShadowSoftness = 0.25

	for _, c in Lighting:GetChildren() do
		if c:IsA("PostEffect") or c:IsA("Atmosphere") or c:IsA("Sky") then
			c:Destroy()
		end
	end
	local atm = Instance.new("Atmosphere")
	atm.Density = 0.32
	atm.Offset = 0.15
	atm.Color = Color3.fromRGB(200, 170, 220)
	atm.Decay = Color3.fromRGB(110, 70, 130)
	atm.Glare = 0.3
	atm.Haze = 1.6
	atm.Parent = Lighting

	local bloom = Instance.new("BloomEffect")
	bloom.Intensity = 0.8
	bloom.Size = 30
	bloom.Threshold = 1.4
	bloom.Parent = Lighting

	local cc = Instance.new("ColorCorrectionEffect")
	cc.Contrast = 0.08
	cc.Saturation = 0.12
	cc.TintColor = Color3.fromRGB(255, 246, 250)
	cc.Parent = Lighting

	local rays = Instance.new("SunRaysEffect")
	rays.Intensity = 0.06
	rays.Spread = 0.6
	rays.Parent = Lighting

	local sky = Instance.new("Sky")
	sky.StarCount = 3000
	sky.CelestialBodiesShown = true
	sky.Parent = Lighting
end

local function road(parent: Instance, from: Vector3, to: Vector3, width: number)
	local mid = (from + to) / 2
	local len = (to - from).Magnitude
	local cf = CFrame.lookAt(mid, to) * CFrame.new(0, 0, 0)
	Build.Part({
		Name = "Road",
		Size = Vector3.new(width, 0.2, len),
		CFrame = cf + Vector3.new(0, 0.1, 0),
		Color = ASPHALT,
		Material = Enum.Material.Asphalt,
		Parent = parent,
	})
	-- líneas discontinuas
	local dashes = math.floor(len / 12)
	for i = 0, dashes - 1 do
		local p = Build.Part({
			Name = "Line",
			Size = Vector3.new(0.6, 0.05, 5),
			CFrame = cf * CFrame.new(0, 0.23, -len / 2 + 6 + i * 12),
			Color = Color3.fromRGB(240, 220, 120),
			Material = Enum.Material.SmoothPlastic,
			CanCollide = false,
			CanQuery = false,
			Parent = parent,
		})
		p.CastShadow = false
	end
	-- bordillos
	for _, side in { -1, 1 } do
		Build.Part({
			Name = "Curb",
			Size = Vector3.new(1.2, 0.6, len),
			CFrame = cf * CFrame.new(side * (width / 2 + 0.6), 0.3, 0),
			Color = SIDEWALK,
			Material = Enum.Material.Concrete,
			Parent = parent,
		})
	end
end

local function streetLight(parent: Instance, pos: Vector3, facing: Vector3)
	local model = Build.Model("StreetLight", parent)
	Build.Part({
		Name = "Pole",
		Size = Vector3.new(0.7, 16, 0.7),
		Position = pos + Vector3.new(0, 8, 0),
		Color = Color3.fromRGB(30, 30, 36),
		Material = Enum.Material.Metal,
		Parent = model,
	})
	local arm = CFrame.lookAt(pos + Vector3.new(0, 16, 0), pos + Vector3.new(0, 16, 0) + facing) * CFrame.new(0, 0, -2)
	Build.Part({ Name = "Arm", Size = Vector3.new(0.5, 0.5, 4), CFrame = arm, Color = Color3.fromRGB(30, 30, 36), Material = Enum.Material.Metal, Parent = model })
	local bulb = Build.Part({
		Name = "Bulb",
		Size = Vector3.new(1.6, 0.5, 1.6),
		CFrame = arm * CFrame.new(0, -0.4, -1.6),
		Color = Color3.fromRGB(255, 226, 170),
		Material = Enum.Material.Neon,
		CanCollide = false,
		Parent = model,
	})
	local l = Instance.new("SpotLight")
	l.Face = Enum.NormalId.Bottom
	l.Angle = 120
	l.Range = 30
	l.Brightness = 3
	l.Color = Color3.fromRGB(255, 214, 160)
	l.Shadows = true
	l.Parent = bulb
	table.insert(streetLights, l :: any)
end

local function building(parent: Instance, pos: Vector3, size: Vector3)
	local rng = Build.Rng
	local model = Build.Model("Building", parent)
	local body = Color3.fromRGB(rng:NextInteger(28, 60), rng:NextInteger(28, 56), rng:NextInteger(40, 72))
	Build.Part({
		Name = "Body",
		Size = size,
		Position = pos + Vector3.new(0, size.Y / 2, 0),
		Color = body,
		Material = if rng:NextNumber() > 0.5 then Enum.Material.Glass else Enum.Material.Concrete,
		Reflectance = 0.05,
		Parent = model,
	})
	local neon = NEONS[rng:NextInteger(1, #NEONS)]
	-- franjas de ventanas iluminadas
	local floors = math.floor(size.Y / 7)
	for f = 1, floors do
		if rng:NextNumber() < 0.65 then
			local y = pos.Y + f * 7 - 2
			local strip = Build.Part({
				Name = "Windows",
				Size = Vector3.new(size.X + 0.2, 1.4, size.Z + 0.2),
				Position = Vector3.new(pos.X, y, pos.Z),
				Color = Color3.fromRGB(255, 230, 170):Lerp(neon, 0.25),
				Material = Enum.Material.Neon,
				CanCollide = false,
				Transparency = 0.15,
				Parent = model,
			})
			strip.CastShadow = false
			table.insert(windowLights, strip)
		end
	end
	-- remate de neón en el techo
	local crown = Build.Part({
		Name = "Crown",
		Size = Vector3.new(size.X + 0.6, 0.6, size.Z + 0.6),
		Position = pos + Vector3.new(0, size.Y + 0.3, 0),
		Color = neon,
		Material = Enum.Material.Neon,
		Parent = model,
	})
	crown.CastShadow = false
	if rng:NextNumber() > 0.6 then
		Build.Part({
			Name = "Antenna",
			Size = Vector3.new(0.4, 10, 0.4),
			Position = pos + Vector3.new(0, size.Y + 5, 0),
			Color = Color3.fromRGB(40, 40, 44),
			Material = Enum.Material.Metal,
			Parent = model,
		})
		local tip = Build.Part({
			Name = "Beacon",
			Size = Vector3.new(0.9, 0.9, 0.9),
			Shape = Enum.PartType.Ball,
			Position = pos + Vector3.new(0, size.Y + 10.2, 0),
			Color = Color3.fromRGB(255, 40, 40),
			Material = Enum.Material.Neon,
			Parent = model,
		})
		tip.CastShadow = false
	end
end

local function tree(parent: Instance, pos: Vector3)
	local rng = Build.Rng
	local model = Build.Model("Tree", parent)
	local h = rng:NextNumber(7, 11)
	Build.Part({
		Name = "Trunk",
		Size = Vector3.new(1.2, h, 1.2),
		Position = pos + Vector3.new(0, h / 2, 0),
		Color = Color3.fromRGB(92, 62, 44),
		Material = Enum.Material.Wood,
		Parent = model,
	})
	for i = 1, 3 do
		local s = rng:NextNumber(5, 7.5)
		Build.Part({
			Name = "Leaves",
			Shape = Enum.PartType.Ball,
			Size = Vector3.new(s, s, s),
			Position = pos + Vector3.new(rng:NextNumber(-1.5, 1.5), h + rng:NextNumber(-0.5, 2) + (i - 1) * 0.8, rng:NextNumber(-1.5, 1.5)),
			Color = Color3.fromRGB(46, 120 + rng:NextInteger(-20, 30), 70),
			Material = Enum.Material.Grass,
			Parent = model,
		})
	end
end

local function bench(parent: Instance, cf: CFrame)
	local model = Build.Model("Bench", parent)
	local seat = Instance.new("Seat")
	seat.Anchored = true
	seat.Size = Vector3.new(6, 0.5, 2)
	seat.CFrame = cf * CFrame.new(0, 1.6, 0)
	seat.Color = Color3.fromRGB(150, 96, 60)
	seat.Material = Enum.Material.WoodPlanks
	seat.TopSurface = Enum.SurfaceType.Smooth
	seat.Parent = model
	Build.Part({ Name = "Back", Size = Vector3.new(6, 2, 0.4), CFrame = cf * CFrame.new(0, 2.8, 0.9), Color = Color3.fromRGB(150, 96, 60), Material = Enum.Material.WoodPlanks, Parent = model })
	for _, x in { -2.6, 2.6 } do
		Build.Part({ Name = "Leg", Size = Vector3.new(0.4, 1.4, 1.8), CFrame = cf * CFrame.new(x, 0.7, 0), Color = Color3.fromRGB(30, 30, 34), Material = Enum.Material.Metal, Parent = model })
	end
end

local function plaza(parent: Instance)
	local model = Build.Model("Plaza", parent)
	Build.Part({
		Name = "PlazaFloor",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.4, 112, 112),
		CFrame = CFrame.new(0, 0.25, 0) * CFrame.Angles(0, 0, math.rad(90)),
		Color = Color3.fromRGB(170, 160, 150),
		Material = Enum.Material.Cobblestone,
		Parent = model,
	})
	Build.Part({
		Name = "PlazaRing",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.42, 70, 70),
		CFrame = CFrame.new(0, 0.26, 0) * CFrame.Angles(0, 0, math.rad(90)),
		Color = Color3.fromRGB(205, 196, 186),
		Material = Enum.Material.Slate,
		Parent = model,
	})
	-- Fuente
	Build.Part({
		Name = "FountainBase",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(2.4, 30, 30),
		CFrame = CFrame.new(0, 1.2, 0) * CFrame.Angles(0, 0, math.rad(90)),
		Color = Color3.fromRGB(200, 196, 190),
		Material = Enum.Material.Marble,
		Parent = model,
	})
	local water = Build.Part({
		Name = "Water",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.4, 27, 27),
		CFrame = CFrame.new(0, 2.3, 0) * CFrame.Angles(0, 0, math.rad(90)),
		Color = Color3.fromRGB(60, 170, 230),
		Material = Enum.Material.Glass,
		Transparency = 0.25,
		Reflectance = 0.2,
		CanCollide = false,
		Parent = model,
	})
	Build.Light(water, Color3.fromRGB(80, 190, 255), 26, 1.2)
	Build.Part({
		Name = "Pillar",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(9, 3, 3),
		CFrame = CFrame.new(0, 6, 0) * CFrame.Angles(0, 0, math.rad(90)),
		Color = Color3.fromRGB(220, 216, 210),
		Material = Enum.Material.Marble,
		Parent = model,
	})
	-- Monumento: anillo de neón giratorio (se anima desde el servidor con atributo)
	local ring = Build.Part({
		Name = "MonumentRing",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.8, 12, 12),
		CFrame = CFrame.new(0, 16, 0),
		Color = Color3.fromRGB(255, 72, 160),
		Material = Enum.Material.Neon,
		CanCollide = false,
		Parent = model,
	})
	ring.CastShadow = false
	ring:SetAttribute("Spin", 40)
	local inner = Build.Part({
		Name = "MonumentCore",
		Shape = Enum.PartType.Ball,
		Size = Vector3.new(4, 4, 4),
		CFrame = CFrame.new(0, 16, 0),
		Color = Color3.fromRGB(84, 196, 255),
		Material = Enum.Material.Neon,
		CanCollide = false,
		Parent = model,
	})
	Build.Light(inner, Color3.fromRGB(200, 120, 255), 40, 2)
	local splash = Instance.new("ParticleEmitter")
	splash.Rate = 40
	splash.Lifetime = NumberRange.new(1, 1.6)
	splash.Speed = NumberRange.new(14, 18)
	splash.SpreadAngle = Vector2.new(12, 12)
	splash.Acceleration = Vector3.new(0, -30, 0)
	splash.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.5), NumberSequenceKeypoint.new(1, 0.1) })
	splash.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.2), NumberSequenceKeypoint.new(1, 1) })
	splash.Color = ColorSequence.new(Color3.fromRGB(170, 220, 255))
	splash.LightEmission = 0.6
	local att = Instance.new("Attachment")
	att.Position = Vector3.new(4.6, 0, 0)
	att.Parent = water
	splash.Parent = att

	-- Bancos alrededor
	for i = 0, 7 do
		local a = math.rad(i * 45 + 22.5)
		local p = Vector3.new(math.cos(a) * 26, 0.4, math.sin(a) * 26)
		bench(model, CFrame.lookAt(p, Vector3.new(0, 0.4, 0)) * CFrame.Angles(0, math.pi, 0))
	end
	-- Árboles
	for i = 0, 11 do
		local a = math.rad(i * 30)
		tree(model, Vector3.new(math.cos(a) * 46, 0.4, math.sin(a) * 46))
	end

	-- Postes de direcciones
	local dirs = {
		{ zone = "Gym", dir = Vector3.new(0, 0, -1) },
		{ zone = "Range", dir = Vector3.new(1, 0, 0) },
		{ zone = "Gallery", dir = Vector3.new(-1, 0, 0) },
		{ zone = "Lounge", dir = Vector3.new(0, 0, 1) },
	}
	for _, d in dirs do
		local zone = Config.Zones[d.zone]
		local base = d.dir * 38 + Vector3.new(0, 0, 0)
		local side = Vector3.new(-d.dir.Z, 0, d.dir.X) * 9
		local pos = base + side
		Build.Part({ Name = "SignPole", Size = Vector3.new(0.6, 10, 0.6), Position = pos + Vector3.new(0, 5, 0), Color = Color3.fromRGB(30, 30, 34), Material = Enum.Material.Metal, Parent = model })
		Build.NeonSign(
			"▲  " .. zone.Display,
			CFrame.lookAt(pos + Vector3.new(0, 9, 0), pos + Vector3.new(0, 9, 0) - d.dir),
			Vector3.new(12, 2.2, 0.4),
			zone.Color,
			model
		)
	end

	local spawn = Instance.new("SpawnLocation")
	spawn.Name = "PlazaSpawn"
	spawn.Anchored = true
	spawn.Size = Vector3.new(12, 1, 12)
	spawn.Position = Config.Zones.Plaza.Spawn - Vector3.new(0, 3.5, 0)
	spawn.Transparency = 1
	spawn.CanCollide = false
	spawn.Duration = 0
	spawn.Neutral = true
	spawn.Parent = model
	local decal = Instance.new("Decal")
	decal.Transparency = 1
	decal.Parent = spawn
end

local function comingSoon(parent: Instance)
	local z = Config.Zones.Soon
	local model = Build.Model("ComingSoon", parent)
	local c = z.Center
	Build.Part({ Name = "Dirt", Size = Vector3.new(100, 0.4, 100), Position = c + Vector3.new(0, 0.2, 0), Color = Color3.fromRGB(120, 96, 70), Material = Enum.Material.Ground, Parent = model })
	-- valla
	for i = 0, 9 do
		for _, side in { -1, 1 } do
			local stripe = if i % 2 == 0 then Color3.fromRGB(255, 160, 40) else Color3.fromRGB(30, 30, 30)
			Build.Part({ Name = "Fence", Size = Vector3.new(10, 6, 0.4), Position = c + Vector3.new(-45 + i * 10, 3, side * 50), Color = stripe, Material = Enum.Material.SmoothPlastic, Parent = model })
			if not (side == 1 and (i == 0)) then
				Build.Part({ Name = "Fence", Size = Vector3.new(0.4, 6, 10), Position = c + Vector3.new(side * 50, 3, -45 + i * 10), Color = stripe, Material = Enum.Material.SmoothPlastic, Parent = model })
			end
		end
	end
	-- grúa
	Build.Part({ Name = "CraneTower", Size = Vector3.new(3, 60, 3), Position = c + Vector3.new(20, 30, -20), Color = Color3.fromRGB(255, 190, 40), Material = Enum.Material.DiamondPlate, Parent = model })
	Build.Part({ Name = "CraneJib", Size = Vector3.new(50, 2, 2), Position = c + Vector3.new(5, 59, -20), Color = Color3.fromRGB(255, 190, 40), Material = Enum.Material.DiamondPlate, Parent = model })
	local hook = Build.Part({ Name = "CraneCable", Size = Vector3.new(0.3, 30, 0.3), Position = c + Vector3.new(-14, 44, -20), Color = Color3.fromRGB(20, 20, 20), Material = Enum.Material.Metal, Parent = model })
	hook.CanCollide = false
	Build.Part({ Name = "CraneLoad", Size = Vector3.new(8, 3, 4), Position = c + Vector3.new(-14, 28, -20), Color = Color3.fromRGB(140, 80, 40), Material = Enum.Material.WoodPlanks, Parent = model })
	-- cimientos y vigas
	for i = 0, 3 do
		for j = 0, 2 do
			Build.Part({ Name = "Beam", Size = Vector3.new(1.4, 14, 1.4), Position = c + Vector3.new(-30 + i * 14, 7, 0 + j * 12), Color = Color3.fromRGB(150, 60, 40), Material = Enum.Material.CorrodedMetal, Parent = model })
		end
	end
	Build.NeonSign("PRÓXIMAMENTE", CFrame.lookAt(c + Vector3.new(0, 14, 50.6), c + Vector3.new(0, 14, 60)), Vector3.new(30, 5, 0.6), Color3.fromRGB(255, 170, 60), model)
	local sub = Build.Part({ Name = "SoonInfo", Size = Vector3.new(30, 3, 0.4), CFrame = CFrame.lookAt(c + Vector3.new(0, 9.5, 50.6), c + Vector3.new(0, 9.5, 60)), Color = Color3.fromRGB(20, 20, 24), Parent = model })
	Build.Sign({ Part = sub, Text = "Nuevas atracciones muy pronto · ¡Vuelve seguido!", TextColor = Color3.fromRGB(255, 230, 200), Glow = true })
	for _, x in { -12, 12 } do
		Build.Part({ Name = "SignPost", Size = Vector3.new(0.8, 17, 0.8), Position = c + Vector3.new(x, 8.5, 51), Color = Color3.fromRGB(30, 30, 34), Material = Enum.Material.Metal, Parent = model })
	end
	-- conos
	for i = 1, 8 do
		local cone = Build.Part({
			Name = "Cone",
			Size = Vector3.new(1.4, 2, 1.4),
			Position = c + Vector3.new(-40 + i * 9, 1.4, 55),
			Color = Color3.fromRGB(255, 110, 30),
			Material = Enum.Material.SmoothPlastic,
			Parent = model,
		})
		cone.Shape = Enum.PartType.Wedge
	end
end

function City.Build(root: Instance)
	setupLighting()
	local folder = Build.Folder("City", root)

	-- Suelo
	Build.Part({
		Name = "Ground",
		Size = Vector3.new(760, 4, 760),
		Position = Vector3.new(0, -2, 0),
		Color = Color3.fromRGB(96, 94, 102),
		Material = Enum.Material.Pavement,
		Parent = folder,
	})
	-- Muros invisibles en el borde
	for _, d in { Vector3.new(1, 0, 0), Vector3.new(-1, 0, 0), Vector3.new(0, 0, 1), Vector3.new(0, 0, -1) } do
		Build.Part({
			Name = "Boundary",
			Size = Vector3.new(if d.X ~= 0 then 2 else 760, 200, if d.Z ~= 0 then 2 else 760),
			Position = d * 370 + Vector3.new(0, 100, 0),
			Transparency = 1,
			Parent = folder,
		})
	end

	-- Calles
	local roads = Build.Folder("Roads", folder)
	road(roads, Vector3.new(-340, 0, 0), Vector3.new(340, 0, 0), 26)
	road(roads, Vector3.new(0, 0, -340), Vector3.new(0, 0, 340), 26)
	for _, s in { -1, 1 } do
		road(roads, Vector3.new(-125, 0, s * 125), Vector3.new(125, 0, s * 125), 18)
		road(roads, Vector3.new(s * 125, 0, -125), Vector3.new(s * 125, 0, 125), 18)
	end

	-- Alumbrado público a lo largo de las avenidas
	local lights = Build.Folder("StreetLights", folder)
	local function free(p: Vector3): boolean
		for _, z in Config.Zones do
			local d = p - z.Center
			if math.abs(d.X) < z.Size.X / 2 + 4 and math.abs(d.Z) < z.Size.Z / 2 + 4 then
				return false
			end
		end
		return true
	end
	for i = -11, 11 do
		local t = i * 28
		if math.abs(t) > 64 then
			for _, spot in { { Vector3.new(t, 0, 16), Vector3.new(0, 0, -1) }, { Vector3.new(16, 0, t), Vector3.new(-1, 0, 0) } } do
				if free(spot[1]) then
					streetLight(lights, spot[1], spot[2])
				end
			end
		end
	end

	plaza(folder)

	-- Manzanas de edificios entre las avenidas y el anillo
	local blocks = Build.Folder("Buildings", folder)
	local rng = Build.Rng
	for _, sx in { -1, 1 } do
		for _, sz in { -1, 1 } do
			for gx = 0, 3 do
				for gz = 0, 3 do
					local x = 30 + gx * 22
					local z = 30 + gz * 22
					if math.sqrt(x * x + z * z) > 72 then
						local size = Vector3.new(rng:NextInteger(14, 18), rng:NextInteger(18, 60), rng:NextInteger(14, 18))
						building(blocks, Vector3.new(sx * x, 0, sz * z), size)
					end
				end
			end
		end
	end
	-- Rascacielos en esquinas exteriores (excepto lote Próximamente y el parque)
	for _, corner in { Vector3.new(1, 0, 1), Vector3.new(-1, 0, 1) } do
		for gx = 0, 3 do
			for gz = 0, 3 do
				local p = Vector3.new(corner.X * (160 + gx * 28), 0, corner.Z * (160 + gz * 28))
				building(blocks, p, Vector3.new(rng:NextInteger(16, 22), rng:NextInteger(40, 110), rng:NextInteger(16, 22)))
			end
		end
	end
	-- Parque (esquina noroeste)
	local park = Build.Folder("Park", folder)
	Build.Part({ Name = "Grass", Size = Vector3.new(110, 0.4, 110), Position = Vector3.new(-215, 0.2, -215), Color = Color3.fromRGB(60, 130, 70), Material = Enum.Material.Grass, Parent = park })
	Build.Part({
		Name = "Pond",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.5, 36, 36),
		CFrame = CFrame.new(-215, 0.3, -215) * CFrame.Angles(0, 0, math.rad(90)),
		Color = Color3.fromRGB(50, 140, 200),
		Material = Enum.Material.Glass,
		Transparency = 0.2,
		Parent = park,
	})
	for i = 1, 22 do
		local a = rng:NextNumber(0, math.pi * 2)
		local r = rng:NextNumber(24, 50)
		tree(park, Vector3.new(-215 + math.cos(a) * r, 0.4, -215 + math.sin(a) * r))
	end
	for i = 0, 3 do
		local a = math.rad(i * 90 + 45)
		local p = Vector3.new(-215 + math.cos(a) * 22, 0.4, -215 + math.sin(a) * 22)
		bench(park, CFrame.lookAt(p, Vector3.new(-215, 0.4, -215)) * CFrame.Angles(0, math.pi, 0))
	end

	comingSoon(folder)
end

-- Ciclo día/noche suave y encendido automático de luces.
function City.StartDayNight()
	task.spawn(function()
		local lastOn: boolean? = nil
		while true do
			local dt = task.wait(0.25)
			-- 1 día = 24 minutos reales
			Lighting.ClockTime = (Lighting.ClockTime + dt * (24 / (24 * 60))) % 24
			local t = Lighting.ClockTime
			local on = t > 17.5 or t < 6.6
			if on ~= lastOn then
				lastOn = on
				for _, l in streetLights do
					l.Enabled = on
				end
				for _, w in windowLights do
					w.Transparency = if on then 0.1 else 0.55
				end
			end
		end
	end)
end

return City

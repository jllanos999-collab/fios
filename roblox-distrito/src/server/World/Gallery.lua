--!strict
-- Galería Pincel Hambriento: 8 puestos de artista con 3 lienzos cada uno + callejón trasero.

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)
local Build = require(script.Parent.Build)

local Gallery = {}

export type SlotInfo = {
	Canvas: Part,
	Surface: Frame,
	Caption: TextLabel,
	BuyPrompt: ProximityPrompt,
}

export type BoothInfo = {
	Index: number,
	Slots: { SlotInfo },
	ClaimPrompt: ProximityPrompt,
	PaintPrompt: ProximityPrompt,
	TipPrompt: ProximityPrompt,
	NameLabel: TextLabel,
	StatsLabel: TextLabel,
	Carpet: BasePart,
	Accent: { BasePart },
}

export type GalleryInfo = {
	Booths: { BoothInfo },
	CollectionPrompt: ProximityPrompt,
}

local function booth(parent: Instance, index: number, origin: CFrame): BoothInfo
	-- origin: centro del suelo del puesto mirando hacia el pasillo (frente = -Z local)
	local model = Build.Model("Booth" .. index, parent)
	local carpet = Build.Part({ Name = "Carpet", Size = Vector3.new(20, 0.2, 14), CFrame = origin * CFrame.new(0, 0.1, 0), Color = Color3.fromRGB(70, 60, 80), Material = Enum.Material.Fabric, Parent = model })
	Build.Part({ Name = "BackWall", Size = Vector3.new(20, 14, 0.8), CFrame = origin * CFrame.new(0, 7, 7), Color = Color3.fromRGB(235, 230, 222), Material = Enum.Material.Plaster, Parent = model })
	local accents: { BasePart } = {}
	for _, x in { -10, 10 } do
		Build.Part({ Name = "SideWall", Size = Vector3.new(0.6, 10, 8), CFrame = origin * CFrame.new(x, 5, 3), Color = Color3.fromRGB(220, 214, 206), Material = Enum.Material.Plaster, Parent = model })
		local a = Build.Part({ Name = "Accent", Size = Vector3.new(0.7, 0.4, 8), CFrame = origin * CFrame.new(x, 10.2, 3), Color = Color3.fromRGB(120, 120, 130), Material = Enum.Material.Neon, CanCollide = false, Parent = model })
		a.CastShadow = false
		table.insert(accents, a)
	end
	-- letrero con el nombre del artista
	local nameBoard = Build.Part({ Name = "NameBoard", Size = Vector3.new(14, 2.4, 0.4), CFrame = origin * CFrame.new(0, 12.6, 6.4), Color = Color3.fromRGB(22, 20, 26), Parent = model })
	local nameGui = Build.Sign({ Part = nameBoard, Text = "Puesto libre", TextColor = Color3.fromRGB(255, 240, 220), Glow = true })
	local nameLabel = nameGui:FindFirstChildOfClass("TextLabel") :: TextLabel

	local slots: { SlotInfo } = {}
	for i = 1, Config.Gallery.SlotsPerBooth do
		local x = (i - 2) * 6.2
		local frame = Build.Part({ Name = "Frame" .. i, Size = Vector3.new(5.6, 5.6, 0.4), CFrame = origin * CFrame.new(x, 6.8, 6.45), Color = Color3.fromRGB(120, 86, 40), Material = Enum.Material.Wood, Parent = model })
		frame.Name = "Frame" .. i
		local canvas = Build.Part({ Name = "Canvas" .. i, Size = Vector3.new(5, 5, 0.2), CFrame = origin * CFrame.new(x, 6.8, 6.2), Color = Color3.fromRGB(245, 245, 240), Material = Enum.Material.SmoothPlastic, Parent = model })
		local gui = Instance.new("SurfaceGui")
		gui.Face = Enum.NormalId.Front
		gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
		gui.PixelsPerStud = 40
		gui.LightInfluence = 0.6
		gui.Parent = canvas
		local surface = Instance.new("Frame")
		surface.Size = UDim2.fromScale(1, 1)
		surface.BackgroundColor3 = Color3.fromRGB(245, 245, 240)
		surface.BorderSizePixel = 0
		surface.Parent = gui
		local empty = Instance.new("TextLabel")
		empty.Name = "Empty"
		empty.Size = UDim2.fromScale(1, 1)
		empty.BackgroundTransparency = 1
		empty.Text = "· vacío ·"
		empty.TextColor3 = Color3.fromRGB(170, 170, 170)
		empty.Font = Enum.Font.GothamMedium
		empty.TextSize = 28
		empty.Parent = surface
		-- placa con título y precio
		local plaque = Build.Part({ Name = "Plaque" .. i, Size = Vector3.new(4.6, 1, 0.2), CFrame = origin * CFrame.new(x, 3.4, 6.3), Color = Color3.fromRGB(30, 26, 22), Parent = model })
		local pg = Build.Sign({ Part = plaque, Text = "", TextColor = Color3.fromRGB(255, 220, 150), Font = Enum.Font.GothamBold, Glow = true })
		local caption = pg:FindFirstChildOfClass("TextLabel") :: TextLabel
		local buy = Build.Prompt(canvas, "Comprar", "Obra", 0.5, 9)
		buy.Enabled = false
		buy.UIOffset = Vector2.new(0, (i - 2) * 10)
		local spot = Instance.new("SpotLight")
		spot.Face = Enum.NormalId.Front
		spot.Range = 9
		spot.Angle = 70
		spot.Brightness = 1.2
		spot.Color = Color3.fromRGB(255, 240, 210)
		local lampPart = Build.Part({ Name = "ArtLamp", Size = Vector3.new(1.4, 0.3, 0.6), CFrame = origin * CFrame.new(x, 10.2, 3.8) * CFrame.Angles(0, math.pi, 0) * CFrame.Angles(math.rad(-40), 0, 0), Color = Color3.fromRGB(30, 30, 30), Material = Enum.Material.Metal, CanCollide = false, Parent = model })
		spot.Parent = lampPart
		table.insert(slots, { Canvas = canvas, Surface = surface, Caption = caption, BuyPrompt = buy })
	end

	-- podio: reclamar, pintar y propinas
	local podium = Build.Part({ Name = "Podium", Size = Vector3.new(3, 3.6, 2), CFrame = origin * CFrame.new(-6, 1.8, -4), Color = Color3.fromRGB(30, 28, 34), Material = Enum.Material.SmoothPlastic, Parent = model })
	local claim = Build.Prompt(podium, "Reclamar puesto", "Puesto " .. index, 0.4, 9)
	local paint = Build.Prompt(podium, "Pintar", "Tu caballete", 0, 9)
	paint.KeyboardKeyCode = Enum.KeyCode.F
	paint.Enabled = false
	-- caballete decorativo
	local easel = Build.Model("Easel", model)
	for _, x in { -0.9, 0.9 } do
		Build.Part({ Name = "Leg", Size = Vector3.new(0.25, 6, 0.25), CFrame = origin * CFrame.new(-6 + x, 3, -1.2) * CFrame.Angles(math.rad(-8), 0, 0), Color = Color3.fromRGB(140, 100, 60), Material = Enum.Material.Wood, Parent = easel })
	end
	Build.Part({ Name = "Board", Size = Vector3.new(2.6, 2.6, 0.15), CFrame = origin * CFrame.new(-6, 4.3, -1.1) * CFrame.Angles(math.rad(-8), 0, 0), Color = Color3.fromRGB(240, 236, 226), Parent = easel })

	local jar = Build.Part({ Name = "TipJar", Shape = Enum.PartType.Cylinder, Size = Vector3.new(2, 1.4, 1.4), CFrame = origin * CFrame.new(6, 1, -4) * CFrame.Angles(0, 0, math.rad(90)), Color = Color3.fromRGB(180, 230, 255), Material = Enum.Material.Glass, Transparency = 0.4, Parent = model })
	local stand = Build.Part({ Name = "JarStand", Size = Vector3.new(2, 1.6, 2), CFrame = origin * CFrame.new(6, -0.3 + 0.8, -4), Color = Color3.fromRGB(30, 28, 34), Parent = model })
	jar.CFrame = stand.CFrame * CFrame.new(0, 1.8, 0) * CFrame.Angles(0, 0, math.rad(90))
	local tip = Build.Prompt(jar, "Dar propina", "Bote de propinas", 0, 9)
	tip.Enabled = false
	local statsBoard = Build.Part({ Name = "Stats", Size = Vector3.new(4, 1.2, 0.2), CFrame = origin * CFrame.new(6, 4.2, -4), Color = Color3.fromRGB(16, 16, 20), Parent = model })
	local sg = Build.Sign({ Part = statsBoard, Text = "", TextColor = Color3.fromRGB(180, 255, 200), Font = Enum.Font.GothamBold, Glow = true })
	local statsLabel = sg:FindFirstChildOfClass("TextLabel") :: TextLabel

	return {
		Index = index,
		Slots = slots,
		ClaimPrompt = claim,
		PaintPrompt = paint,
		TipPrompt = tip,
		NameLabel = nameLabel,
		StatsLabel = statsLabel,
		Carpet = carpet,
		Accent = accents,
	}
end

local function alley(parent: Instance)
	-- callejón detrás de la galería: contenedores, grafitis, luz parpadeante (la rejilla la pone SecretService)
	local folder = Build.Folder("Alley", parent)
	local g = Config.SecretGrate
	Build.Part({ Name = "AlleyFloor", Size = Vector3.new(26, 0.3, 90), Position = Vector3.new(g.X, 0.15, 0), Color = Color3.fromRGB(56, 54, 58), Material = Enum.Material.Asphalt, Parent = folder })
	Build.Part({ Name = "AlleyWall", Size = Vector3.new(2, 22, 100), Position = Vector3.new(g.X - 14, 11, 0), Color = Color3.fromRGB(80, 58, 50), Material = Enum.Material.Brick, Parent = folder })
	for i, z in { -30, 10 } do
		Build.Part({ Name = "Dumpster", Size = Vector3.new(5, 4.4, 8), Position = Vector3.new(g.X - 9.5, 2.2, z), Color = if i == 1 then Color3.fromRGB(40, 90, 60) else Color3.fromRGB(50, 60, 110), Material = Enum.Material.Metal, Parent = folder })
	end
	local graffiti = Build.Part({ Name = "Graffiti", Size = Vector3.new(0.2, 8, 22), Position = Vector3.new(g.X - 12.9, 6, -8), Color = Color3.fromRGB(80, 58, 50), Material = Enum.Material.Brick, Parent = folder })
	Build.Sign({ Part = graffiti, Face = Enum.NormalId.Right, Text = "LO QUE BUSCAS ESTÁ ABAJO", TextColor = Color3.fromRGB(255, 70, 90), Font = Enum.Font.PermanentMarker, Glow = false })
	local lamp = Build.Part({ Name = "AlleyLamp", Size = Vector3.new(1.4, 0.6, 1.4), Position = Vector3.new(g.X - 12, 12, g.Z), Color = Color3.fromRGB(255, 200, 140), Material = Enum.Material.Neon, CanCollide = false, Parent = folder })
	lamp:SetAttribute("Flicker", true)
	Build.Light(lamp, Color3.fromRGB(255, 180, 120), 22, 1.6)
end

function Gallery.Build(root: Instance): GalleryInfo
	local zone = Config.Zones.Gallery
	local c = zone.Center
	local folder = Build.Folder("Gallery", root)
	Build.Room({
		Center = c,
		Size = Vector3.new(106, 22, 96),
		Wall = 2,
		WallColor = Color3.fromRGB(240, 236, 228),
		WallMaterial = Enum.Material.Plaster,
		FloorColor = Color3.fromRGB(150, 110, 80),
		FloorMaterial = Enum.Material.WoodPlanks,
		RoofColor = Color3.fromRGB(60, 56, 66),
		DoorWidth = 18,
		DoorHeight = 16,
		DoorSide = "Right",
		Parent = folder,
	})
	Build.NeonSign("PINCEL HAMBRIENTO", CFrame.lookAt(Vector3.new(c.X + 55.4, 20, c.Z), Vector3.new(c.X + 80, 20, c.Z)), Vector3.new(40, 5, 0.6), zone.Color, folder)
	local sub = Build.Part({ Name = "GallerySub", Size = Vector3.new(30, 2.2, 0.4), CFrame = CFrame.lookAt(Vector3.new(c.X + 55.3, 16.5, c.Z), Vector3.new(c.X + 80, 16.5, c.Z)), Color = Color3.fromRGB(16, 16, 20), Parent = folder })
	Build.Sign({ Part = sub, Text = "GALERÍA DE ARTE · PINTA Y VENDE", TextColor = Color3.fromRGB(240, 220, 255), Glow = true })

	local booths: { BoothInfo } = {}
	local floorY = c.Y + 1
	for i = 1, Config.Gallery.Booths do
		local row = if i <= 4 then -1 else 1
		local col = (i - 1) % 4
		local x = c.X - 39 + col * 22
		local z = c.Z + row * 40
		-- el puesto mira hacia el pasillo central
		local origin = CFrame.lookAt(Vector3.new(x, floorY, z), Vector3.new(x, floorY, c.Z))
		table.insert(booths, booth(folder, i, origin))
	end

	-- centro: bancos, esculturas y kiosco de colección
	for _, x in { -20, 20 } do
		local seat = Instance.new("Seat")
		seat.Anchored = true
		seat.Size = Vector3.new(8, 1.2, 3)
		seat.Position = Vector3.new(c.X + x, floorY + 1.2, c.Z)
		seat.Color = Color3.fromRGB(40, 36, 46)
		seat.Material = Enum.Material.Fabric
		seat.Parent = folder
	end
	local pedestal = Build.Part({ Name = "Pedestal", Size = Vector3.new(4, 4, 4), Position = Vector3.new(c.X, floorY + 2, c.Z), Color = Color3.fromRGB(250, 250, 250), Material = Enum.Material.Marble, Parent = folder })
	local sculpture = Build.Part({ Name = "Sculpture", Shape = Enum.PartType.Ball, Size = Vector3.new(3.4, 3.4, 3.4), Position = pedestal.Position + Vector3.new(0, 3.8, 0), Color = Color3.fromRGB(196, 120, 255), Material = Enum.Material.Glass, Reflectance = 0.3, Parent = folder })
	sculpture:SetAttribute("Spin", 25)
	sculpture:SetAttribute("Bob", 0.6)
	Build.Light(sculpture, Color3.fromRGB(196, 120, 255), 16, 1.2)
	local kiosk = Build.Part({ Name = "CollectionKiosk", Size = Vector3.new(5, 6, 2), Position = Vector3.new(c.X + 40, floorY + 3, c.Z - 12), Color = Color3.fromRGB(26, 24, 32), Parent = folder })
	kiosk.CFrame = CFrame.lookAt(kiosk.Position, kiosk.Position + Vector3.new(0, 0, 1))
	Build.Sign({ Part = kiosk, Text = "MI COLECCIÓN\n🖼", TextColor = Color3.fromRGB(220, 190, 255), Glow = true })
	local collectionPrompt = Build.Prompt(kiosk, "Ver mi colección", "Obras compradas", 0, 9)
	for i = 0, 2 do
		local ch = Build.Part({ Name = "Chandelier", Shape = Enum.PartType.Ball, Size = Vector3.new(2.5, 2.5, 2.5), Position = Vector3.new(c.X - 30 + i * 30, 19, c.Z), Color = Color3.fromRGB(255, 240, 210), Material = Enum.Material.Neon, CanCollide = false, Parent = folder })
		Build.Light(ch, Color3.fromRGB(255, 236, 210), 36, 1.2)
	end

	alley(folder)

	return { Booths = booths, CollectionPrompt = collectionPrompt }
end

return Gallery

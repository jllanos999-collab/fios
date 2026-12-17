--!strict
-- Salón Sereno: ambiente cálido, mesa del juego Magnate y rincones "próximamente".

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)
local BoardData = require(Shared.BoardData)
local Build = require(script.Parent.Build)

local Lounge = {}

export type LoungeInfo = {
	BoardCenter: Vector3, -- superficie del tablero
	SpacePositions: { [number]: Vector3 },
	SpaceRotations: { [number]: CFrame },
	SpaceParts: { [number]: BasePart },
	Pieces: Folder,
	Seats: { Seat },
	SeatPrompts: { ProximityPrompt },
	CameraCFrames: { CFrame },
	InfoLabel: TextLabel,
}

local function sofa(parent: Instance, cf: CFrame, color: Color3)
	local m = Build.Model("Sofa", parent)
	local seat = Instance.new("Seat")
	seat.Anchored = true
	seat.Size = Vector3.new(8, 1.4, 3.2)
	seat.CFrame = cf * CFrame.new(0, 1.6, 0)
	seat.Color = color
	seat.Material = Enum.Material.Fabric
	seat.Parent = m
	Build.Part({ Name = "Base", Size = Vector3.new(8.4, 1.2, 3.6), CFrame = cf * CFrame.new(0, 0.6, 0), Color = color:Lerp(Color3.new(0, 0, 0), 0.3), Material = Enum.Material.Fabric, Parent = m })
	Build.Part({ Name = "Back", Size = Vector3.new(8.4, 3, 1), CFrame = cf * CFrame.new(0, 2.6, 1.6), Color = color, Material = Enum.Material.Fabric, Parent = m })
	for _, x in { -4.2, 4.2 } do
		Build.Part({ Name = "Arm", Size = Vector3.new(0.9, 2.2, 3.6), CFrame = cf * CFrame.new(x, 1.6, 0), Color = color, Material = Enum.Material.Fabric, Parent = m })
	end
end

local function plant(parent: Instance, pos: Vector3)
	Build.Part({ Name = "Pot", Shape = Enum.PartType.Cylinder, Size = Vector3.new(2.2, 2.4, 2.4), CFrame = CFrame.new(pos + Vector3.new(0, 1.1, 0)) * CFrame.Angles(0, 0, math.rad(90)), Color = Color3.fromRGB(190, 110, 70), Material = Enum.Material.Slate, Parent = parent })
	for i = 1, 3 do
		Build.Part({ Name = "Leaf", Shape = Enum.PartType.Ball, Size = Vector3.new(2.6, 3.4, 2.6), Position = pos + Vector3.new(math.cos(i * 2.1) * 0.7, 3 + i * 0.5, math.sin(i * 2.1) * 0.7), Color = Color3.fromRGB(60, 140 + i * 10, 70), Material = Enum.Material.Grass, Parent = parent })
	end
end

function Lounge.Build(root: Instance): LoungeInfo
	local zone = Config.Zones.Lounge
	local c = zone.Center
	local folder = Build.Folder("Lounge", root)
	local floorY = c.Y + 1
	Build.Room({
		Center = c,
		Size = Vector3.new(96, 20, 86),
		Wall = 2,
		WallColor = Color3.fromRGB(150, 110, 84),
		WallMaterial = Enum.Material.WoodPlanks,
		FloorColor = Color3.fromRGB(110, 70, 50),
		FloorMaterial = Enum.Material.WoodPlanks,
		RoofColor = Color3.fromRGB(70, 50, 40),
		DoorWidth = 16,
		DoorHeight = 14,
		DoorSide = "Back",
		Parent = folder,
	})
	Build.NeonSign("SALÓN SERENO", CFrame.lookAt(Vector3.new(c.X, 18, c.Z - 44.4), Vector3.new(c.X, 18, c.Z - 60)), Vector3.new(32, 5, 0.6), zone.Color, folder)
	local sub = Build.Part({ Name = "LoungeSub", Size = Vector3.new(24, 2.2, 0.4), CFrame = CFrame.lookAt(Vector3.new(c.X, 14.6, c.Z - 44.3), Vector3.new(c.X, 14.6, c.Z - 60)), Color = Color3.fromRGB(16, 16, 20), Parent = folder })
	Build.Sign({ Part = sub, Text = "JUEGOS DE MESA · TÉ · CALMA", TextColor = Color3.fromRGB(220, 255, 230), Glow = true })

	-- Alfombra grande
	Build.Part({ Name = "Rug", Size = Vector3.new(50, 0.1, 50), Position = Vector3.new(c.X, floorY + 0.05, c.Z), Color = Color3.fromRGB(120, 40, 50), Material = Enum.Material.Fabric, Parent = folder })
	Build.Part({ Name = "RugInner", Size = Vector3.new(46, 0.12, 46), Position = Vector3.new(c.X, floorY + 0.06, c.Z), Color = Color3.fromRGB(150, 60, 64), Material = Enum.Material.Fabric, Parent = folder })

	-- ===== Mesa de Magnate =====
	local boardSize = 30
	local tableTop = floorY + 3.6
	Build.Part({ Name = "TableLeg", Shape = Enum.PartType.Cylinder, Size = Vector3.new(3.4, 4, 4), CFrame = CFrame.new(c.X, floorY + 1.7, c.Z) * CFrame.Angles(0, 0, math.rad(90)), Color = Color3.fromRGB(70, 44, 30), Material = Enum.Material.Wood, Parent = folder })
	Build.Part({ Name = "TableTop", Size = Vector3.new(boardSize + 4, 0.6, boardSize + 4), Position = Vector3.new(c.X, tableTop - 0.3, c.Z), Color = Color3.fromRGB(80, 50, 34), Material = Enum.Material.Wood, Parent = folder })
	local boardTop = tableTop + 0.2
	Build.Part({ Name = "Board", Size = Vector3.new(boardSize, 0.2, boardSize), Position = Vector3.new(c.X, tableTop + 0.1, c.Z), Color = Color3.fromRGB(220, 236, 220), Material = Enum.Material.SmoothPlastic, Parent = folder })
	local center = Build.Part({ Name = "BoardCenter", Size = Vector3.new(boardSize * 0.62, 0.05, boardSize * 0.62), Position = Vector3.new(c.X, boardTop + 0.03, c.Z), Transparency = 1, CanCollide = false, Parent = folder })
	local cgui = Build.Sign({ Part = center, Face = Enum.NormalId.Top, Text = "MAGNATE", TextColor = Color3.fromRGB(30, 110, 70), Font = Enum.Font.GothamBlack })
	local cl = cgui:FindFirstChildOfClass("TextLabel") :: TextLabel
	cl.Rotation = -45

	local spacesFolder = Build.Folder("Spaces", folder)
	local cell = boardSize / 9
	local half = boardSize / 2
	local positions: { [number]: Vector3 } = {}
	local rotations: { [number]: CFrame } = {}
	local parts: { [number]: BasePart } = {}
	for i = 0, BoardData.Count - 1 do
		local side = i // 8
		local k = i % 8
		local u, v
		local e = half - cell / 2
		if side == 0 then
			u, v = e - k * cell, e
		elseif side == 1 then
			u, v = -e, e - k * cell
		elseif side == 2 then
			u, v = -e + k * cell, -e
		else
			u, v = e, -e + k * cell
		end
		local rot = CFrame.Angles(0, -side * math.pi / 2, 0)
		local pos = Vector3.new(c.X + u, boardTop, c.Z + v)
		positions[i] = pos
		rotations[i] = rot
		local space = BoardData.Spaces[i]
		local p = Build.Part({
			Name = "Space" .. i,
			Size = Vector3.new(cell - 0.12, 0.08, cell - 0.12),
			CFrame = CFrame.new(pos + Vector3.new(0, 0.04, 0)) * rot,
			Color = Color3.fromRGB(246, 244, 236),
			Material = Enum.Material.SmoothPlastic,
			Parent = spacesFolder,
		})
		parts[i] = p
		local gui = Instance.new("SurfaceGui")
		gui.Face = Enum.NormalId.Top
		gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
		gui.PixelsPerStud = 60
		gui.LightInfluence = 0.4
		gui.Parent = p
		local holder = Instance.new("Frame")
		holder.Size = UDim2.fromScale(1, 1)
		holder.BackgroundTransparency = 1
		holder.Parent = gui
		if space.Group then
			local band = Instance.new("Frame")
			band.Size = UDim2.fromScale(1, 0.24)
			band.BackgroundColor3 = BoardData.Groups[space.Group].Color
			band.BorderSizePixel = 0
			band.Parent = holder
		end
		local name = Instance.new("TextLabel")
		name.BackgroundTransparency = 1
		name.Position = UDim2.fromScale(0.05, 0.27)
		name.Size = UDim2.fromScale(0.9, 0.42)
		name.TextScaled = true
		name.Font = Enum.Font.GothamBold
		name.TextColor3 = Color3.fromRGB(30, 30, 34)
		local icon = ""
		if space.Kind == "Chance" then
			icon = "❓ "
		elseif space.Kind == "Station" then
			icon = "🚇 "
		elseif space.Kind == "Utility" then
			icon = "⚡ "
		elseif space.Kind == "Tax" then
			icon = "💸 "
		elseif space.Kind == "Start" then
			icon = "➜ "
		elseif space.Kind == "Jail" then
			icon = "🔒 "
		elseif space.Kind == "GoToJail" then
			icon = "👮 "
		elseif space.Kind == "Free" then
			icon = "🌳 "
		end
		name.Text = icon .. space.Name
		name.Parent = holder
		local price = Instance.new("TextLabel")
		price.BackgroundTransparency = 1
		price.Position = UDim2.fromScale(0.05, 0.72)
		price.Size = UDim2.fromScale(0.9, 0.22)
		price.TextScaled = true
		price.Font = Enum.Font.GothamMedium
		price.TextColor3 = Color3.fromRGB(70, 70, 80)
		price.Text = if space.Price then "$" .. space.Price elseif space.Amount then "-$" .. space.Amount else ""
		price.Parent = holder
	end

	local pieces = Build.Folder("Pieces", folder)

	-- Sillas: una por lado, mirando hacia el tablero
	local seats: { Seat } = {}
	local prompts: { ProximityPrompt } = {}
	local cams: { CFrame } = {}
	local dirs = { Vector3.new(0, 0, 1), Vector3.new(-1, 0, 0), Vector3.new(0, 0, -1), Vector3.new(1, 0, 0) }
	for i, d in dirs do
		local pos = Vector3.new(c.X, floorY, c.Z) + d * (half + 5)
		local cf = CFrame.lookAt(pos, Vector3.new(c.X, floorY, c.Z))
		local seat = Instance.new("Seat")
		seat.Name = "MagnateSeat" .. i
		seat.Anchored = true
		seat.Size = Vector3.new(3.4, 0.8, 3.4)
		seat.CFrame = cf * CFrame.new(0, 2.2, 0)
		seat.Color = Color3.fromRGB(60, 120, 90)
		seat.Material = Enum.Material.Fabric
		seat.Parent = folder
		Build.Part({ Name = "ChairBack", Size = Vector3.new(3.4, 4, 0.6), CFrame = cf * CFrame.new(0, 4, 1.7), Color = Color3.fromRGB(70, 44, 30), Material = Enum.Material.Wood, Parent = folder })
		Build.Part({ Name = "ChairBase", Size = Vector3.new(3, 1.8, 3), CFrame = cf * CFrame.new(0, 0.9, 0), Color = Color3.fromRGB(70, 44, 30), Material = Enum.Material.Wood, Parent = folder })
		local prompt = Build.Prompt(seat, "Sentarse a jugar", "Magnate · Silla " .. i, 0, 8)
		table.insert(seats, seat)
		table.insert(prompts, prompt)
		local camPos = Vector3.new(c.X, boardTop, c.Z) + d * (half + 10) + Vector3.new(0, 24, 0)
		table.insert(cams, CFrame.lookAt(camPos, Vector3.new(c.X, boardTop, c.Z) + d * 2))
	end

	-- lámpara sobre la mesa
	local lamp = Build.Part({ Name = "TableLamp", Shape = Enum.PartType.Cylinder, Size = Vector3.new(1, 8, 8), CFrame = CFrame.new(c.X, floorY + 17, c.Z) * CFrame.Angles(0, 0, math.rad(90)), Color = Color3.fromRGB(255, 230, 180), Material = Enum.Material.Neon, CanCollide = false, Parent = folder })
	local spot = Instance.new("SpotLight")
	spot.Face = Enum.NormalId.Left
	spot.Angle = 90
	spot.Range = 26
	spot.Brightness = 2.2
	spot.Color = Color3.fromRGB(255, 226, 180)
	spot.Shadows = true
	spot.Parent = lamp

	-- panel informativo junto a la mesa
	local infoPart = Build.Part({ Name = "MagnateInfo", Size = Vector3.new(12, 7, 0.5), CFrame = CFrame.lookAt(Vector3.new(c.X + 30, floorY + 5, c.Z - 20), Vector3.new(c.X, floorY + 5, c.Z)), Color = Color3.fromRGB(26, 20, 16), Parent = folder })
	local ig = Build.Sign({ Part = infoPart, Text = "MAGNATE\nSiéntate para jugar (2-4)\nSi juegas solo, añade bots", TextColor = Color3.fromRGB(230, 255, 230), Glow = true, Font = Enum.Font.GothamBold })
	local infoLabel = ig:FindFirstChildOfClass("TextLabel") :: TextLabel

	-- Decoración: chimenea, sofás, estanterías, plantas
	local fire = Build.Part({ Name = "Fireplace", Size = Vector3.new(14, 10, 3), Position = Vector3.new(c.X, floorY + 5, c.Z + 41.5), Color = Color3.fromRGB(110, 100, 96), Material = Enum.Material.Cobblestone, Parent = folder })
	local hearth = Build.Part({ Name = "Hearth", Size = Vector3.new(8, 4, 1), Position = Vector3.new(c.X, floorY + 2, c.Z + 39.9), Color = Color3.fromRGB(20, 14, 12), Parent = folder })
	local flame = Instance.new("Fire")
	flame.Size = 6
	flame.Heat = 6
	flame.Color = Color3.fromRGB(255, 140, 40)
	flame.SecondaryColor = Color3.fromRGB(255, 220, 80)
	flame.Parent = hearth
	Build.Light(hearth, Color3.fromRGB(255, 150, 70), 24, 2)
	hearth:SetAttribute("Flicker", true)
	local _ = fire
	sofa(folder, CFrame.lookAt(Vector3.new(c.X - 12, floorY, c.Z + 32), Vector3.new(c.X - 12, floorY, c.Z + 50)) * CFrame.Angles(0, math.pi, 0), Color3.fromRGB(60, 90, 120))
	sofa(folder, CFrame.lookAt(Vector3.new(c.X + 12, floorY, c.Z + 32), Vector3.new(c.X + 12, floorY, c.Z + 50)) * CFrame.Angles(0, math.pi, 0), Color3.fromRGB(60, 90, 120))
	for i = 0, 3 do
		local shelf = Build.Part({ Name = "Bookshelf", Size = Vector3.new(2, 14, 10), Position = Vector3.new(c.X - 46, floorY + 7, c.Z - 24 + i * 14), Color = Color3.fromRGB(90, 60, 40), Material = Enum.Material.Wood, Parent = folder })
		for row = 0, 3 do
			for b = 0, 5 do
				Build.Part({
					Name = "Book",
					Size = Vector3.new(1.4, 2.4, 1.2),
					Position = shelf.Position + Vector3.new(1.2, -5 + row * 3.2, -3.6 + b * 1.45),
					Color = Color3.fromHSV(((i * 24 + row * 6 + b) * 0.137) % 1, 0.55, 0.65),
					Material = Enum.Material.SmoothPlastic,
					Parent = folder,
				})
			end
		end
	end
	for _, p in { Vector3.new(-44, 0, -40), Vector3.new(44, 0, -40), Vector3.new(-44, 0, 40), Vector3.new(44, 0, 40), Vector3.new(30, 0, 30), Vector3.new(-30, 0, 30) } do
		plant(folder, Vector3.new(c.X, floorY, c.Z) + p)
	end
	-- mesas "próximamente"
	local soon = { "AJEDREZ", "DAMAS", "DOMINÓ" }
	for i, name in soon do
		local pos = Vector3.new(c.X + 38, floorY, c.Z - 24 + (i - 1) * 18)
		Build.Part({ Name = "SmallTable", Size = Vector3.new(6, 0.4, 6), Position = pos + Vector3.new(0, 3, 0), Color = Color3.fromRGB(90, 60, 40), Material = Enum.Material.Wood, Parent = folder })
		Build.Part({ Name = "SmallLeg", Size = Vector3.new(0.8, 3, 0.8), Position = pos + Vector3.new(0, 1.5, 0), Color = Color3.fromRGB(60, 40, 28), Material = Enum.Material.Wood, Parent = folder })
		local tag = Build.Part({ Name = "SoonTag", Size = Vector3.new(5, 1.6, 0.2), CFrame = CFrame.lookAt(pos + Vector3.new(0, 4.4, 0), pos + Vector3.new(-10, 4.4, 0)), Color = Color3.fromRGB(20, 20, 24), Parent = folder })
		Build.Sign({ Part = tag, Text = name .. " · PRÓXIMAMENTE", TextColor = Color3.fromRGB(255, 220, 150), Glow = true, Font = Enum.Font.GothamBold })
	end
	for i = 0, 3 do
		local l = Build.Part({ Name = "WarmLamp", Shape = Enum.PartType.Ball, Size = Vector3.new(1.6, 1.6, 1.6), Position = Vector3.new(c.X - 30 + i * 20, floorY + 16, c.Z - 30), Color = Color3.fromRGB(255, 210, 150), Material = Enum.Material.Neon, CanCollide = false, Parent = folder })
		Build.Light(l, Color3.fromRGB(255, 200, 140), 22, 1)
	end

	return {
		BoardCenter = Vector3.new(c.X, boardTop, c.Z),
		SpacePositions = positions,
		SpaceRotations = rotations,
		SpaceParts = parts,
		Pieces = pieces,
		Seats = seats,
		SeatPrompts = prompts,
		CameraCFrames = cams,
		InfoLabel = infoLabel,
	}
end

return Lounge

--!strict
-- Viajes entre zonas y el secreto del sótano (código de 4 dígitos escondido por la ciudad).

local Players = game:GetService("Players")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
local Config = require(Shared.Config)
local Net = require(Shared.Net)
local Build = require(script.Parent.Parent.World.Build)
local DataService = require(script.Parent.DataService)
local ActivityService = require(script.Parent.ActivityService)

local ZoneService = {}

local code = ""
local lastTeleport: { [Player]: number } = {}
local attempts: { [Player]: { count: number, since: number } } = {}
local basementArrival: CFrame = CFrame.new(Config.Zones.Basement.Spawn)

local function placeDigits(root: Instance)
	local folder = Build.Folder("SecretDigits", root)
	local g, r, ga, l = Config.Zones.Gym.Center, Config.Zones.Range.Center, Config.Zones.Gallery.Center, Config.Zones.Lounge.Center
	local spots = {
		-- { posición, punto hacia el que mira }
		{ g + Vector3.new(57.6, 9, 22), g + Vector3.new(0, 9, 22) },
		{ r + Vector3.new(-30, 6, -8.8), r + Vector3.new(-30, 6, 10) },
		{ ga + Vector3.new(-52.6, 16, 0), ga + Vector3.new(0, 16, 0) },
		{ l + Vector3.new(0, 13, 42.9), l + Vector3.new(0, 13, 0) },
	}
	for i, s in spots do
		local plaque = Build.Part({
			Name = "Marca" .. i,
			Size = Vector3.new(2.2, 1.4, 0.1),
			CFrame = CFrame.lookAt(s[1], s[2]),
			Color = Color3.fromRGB(24, 20, 20),
			CanCollide = false,
			Parent = folder,
		})
		Build.Sign({
			Part = plaque,
			Text = i .. "º · " .. string.sub(code, i, i),
			TextColor = Color3.fromRGB(220, 40, 50),
			Font = Enum.Font.PermanentMarker,
			Glow = true,
		})
	end
end

local function teleportToBasement(player: Player)
	ActivityService.Leave(player)
	ActivityService.Teleport(player, basementArrival)
end

function ZoneService.Start(root: Instance, basementInfo: { Arrival: CFrame, ExitPrompt: ProximityPrompt })
	local rng = Random.new()
	for _ = 1, 4 do
		code ..= tostring(rng:NextInteger(0, 9))
	end
	basementArrival = basementInfo.Arrival
	placeDigits(root)

	-- rejilla del callejón
	local gratePos = Config.SecretGrate
	local grate = Build.Part({
		Name = "RejillaOxidada",
		Size = Vector3.new(5, 0.3, 5),
		Position = gratePos + Vector3.new(0, 0.35, 0),
		Color = Color3.fromRGB(70, 50, 40),
		Material = Enum.Material.CorrodedMetal,
		Parent = root,
	})
	for i = -2, 2 do
		Build.Part({ Name = "Bar", Size = Vector3.new(0.3, 0.1, 4.6), Position = grate.Position + Vector3.new(i * 0.9, 0.2, 0), Color = Color3.fromRGB(40, 30, 26), Material = Enum.Material.Metal, CanCollide = false, Parent = grate })
	end
	local prompt = Build.Prompt(grate, "Examinar", "Rejilla oxidada", 1, 7)
	prompt.Style = Enum.ProximityPromptStyle.Default
	prompt.Triggered:Connect(function(player)
		local profile = DataService.Get(player)
		if not profile then
			return
		end
		if profile.SecretFound then
			teleportToBasement(player)
		else
			Net.Event("SecretPrompt"):FireClient(player)
		end
	end)

	Net.Event("SecretCode").OnServerEvent:Connect(function(player, guess)
		if typeof(guess) ~= "string" or #guess > 8 then
			return
		end
		local root = ActivityService.Root(player)
		if not root or (root.Position - gratePos).Magnitude > 14 then
			return
		end
		local now = os.clock()
		local a = attempts[player]
		if not a or now - a.since > 60 then
			local fresh = { count = 0, since = now }
			attempts[player] = fresh
			a = fresh
		end
		assert(a)
		a.count += 1
		if a.count > 6 then
			ActivityService.Notify(player, "La rejilla no cede... espera un minuto.", "Error")
			return
		end
		if guess == code then
			local profile = DataService.Get(player)
			if profile and not profile.SecretFound then
				profile.SecretFound = true
				DataService.AddCoins(player, Config.Rewards.SecretFound, "¡Descubriste El Sótano!")
			end
			Net.Event("SecretCode"):FireClient(player, true)
			task.wait(0.6)
			teleportToBasement(player)
		else
			Net.Event("SecretCode"):FireClient(player, false)
		end
	end)

	basementInfo.ExitPrompt.Triggered:Connect(function(player)
		ActivityService.Leave(player)
		ActivityService.Teleport(player, CFrame.new(gratePos + Vector3.new(4, 4, 0)))
	end)

	Net.Event("ZoneTeleport").OnServerEvent:Connect(function(player, zoneName)
		if typeof(zoneName) ~= "string" then
			return
		end
		local zone = Config.Zones[zoneName]
		if not zone then
			return
		end
		local now = os.clock()
		if lastTeleport[player] and now - lastTeleport[player] < 3 then
			return
		end
		local profile = DataService.Get(player)
		if zone.Secret and not (profile and profile.SecretFound) then
			ActivityService.Notify(player, "Todavía no conoces ese lugar...", "Error")
			return
		end
		lastTeleport[player] = now
		ActivityService.Leave(player)
		if zoneName == "Basement" then
			ActivityService.Teleport(player, basementArrival)
		else
			local center = zone.Center
			ActivityService.Teleport(player, CFrame.lookAt(zone.Spawn, Vector3.new(center.X, zone.Spawn.Y, center.Z)))
		end
	end)

	Players.PlayerRemoving:Connect(function(p)
		lastTeleport[p] = nil
		attempts[p] = nil
	end)
end

return ZoneService

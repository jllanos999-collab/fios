--!strict
-- Capa de red: el servidor crea los Remotes y el cliente los espera.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local EVENTS = {
	-- general
	"Notify", "ZoneTeleport", "SecretCode", "SecretPrompt", "DataSync", "Sfx",
	-- boxeo
	"BoxInput", "BoxState", "BoxFx", "BoxStyle", "BoxMenu",
	-- tiro
	"WeaponFire", "WeaponReload", "WeaponFx", "ArenaEvent", "ArenaLoadout", "RangeEvent",
	-- galería
	"GalleryOpenPaint", "GallerySubmit", "GalleryAction", "GalleryCollection",
	-- ruleta
	"RouletteAction", "RouletteState",
	-- magnate
	"MagnateAction", "MagnateState",
}

local FUNCTIONS = {
	"GetProfile",
}

local Net = {}

local folder: Folder

if RunService:IsServer() then
	local existing = ReplicatedStorage:FindFirstChild("Remotes")
	if existing then
		folder = existing :: Folder
	else
		folder = Instance.new("Folder")
		folder.Name = "Remotes"
		folder.Parent = ReplicatedStorage
	end
	for _, name in EVENTS do
		if not folder:FindFirstChild(name) then
			local r = Instance.new("RemoteEvent")
			r.Name = name
			r.Parent = folder
		end
	end
	for _, name in FUNCTIONS do
		if not folder:FindFirstChild(name) then
			local r = Instance.new("RemoteFunction")
			r.Name = name
			r.Parent = folder
		end
	end
else
	folder = ReplicatedStorage:WaitForChild("Remotes") :: Folder
end

function Net.Event(name: string): RemoteEvent
	return folder:WaitForChild(name) :: RemoteEvent
end

function Net.Function(name: string): RemoteFunction
	return folder:WaitForChild(name) :: RemoteFunction
end

return Net

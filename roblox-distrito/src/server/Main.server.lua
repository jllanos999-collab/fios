-- Punto de entrada del servidor de Distrito Neón.
-- Construye la ciudad y arranca cada servicio en orden.

local Players = game:GetService("Players")

local Shared = game:GetService("ReplicatedStorage"):WaitForChild("Shared")
require(Shared.Net) -- crea los Remotes antes que nada

local World = script.Parent.World
local Services = script.Parent.Services

local DataService = require(Services.DataService)
local ActivityService = require(Services.ActivityService)

Players.RespawnTime = 3
ActivityService.Start()
DataService.Start()

local root = workspace:FindFirstChild("Distrito")
if root then
	root:Destroy()
end
root = Instance.new("Folder")
root.Name = "Distrito"
root.Parent = workspace

local t0 = os.clock()
local City = require(World.City)
City.Build(root)
local gymInfo = require(World.Gym).Build(root)
local rangeInfo = require(World.Range).Build(root)
local galleryInfo = require(World.Gallery).Build(root)
local loungeInfo = require(World.Lounge).Build(root)
local basementInfo = require(World.Basement).Build(root)
City.StartDayNight()
print(string.format("[Distrito Neón] mapa construido en %.2fs", os.clock() - t0))

local function start(name: string, fn: () -> ())
	local ok, err = pcall(fn)
	if not ok then
		warn("[Distrito Neón] error iniciando " .. name .. ": " .. tostring(err))
	end
end

start("ZoneService", function()
	require(Services.ZoneService).Start(root, basementInfo)
end)
start("BoxingService", function()
	require(Services.BoxingService).Start(gymInfo)
end)
start("WeaponService", function()
	require(Services.WeaponService).Start(rangeInfo)
end)
start("GalleryService", function()
	require(Services.GalleryService).Start(galleryInfo)
end)
start("RouletteService", function()
	require(Services.RouletteService).Start(basementInfo)
end)
start("MagnateService", function()
	require(Services.MagnateService).Start(loungeInfo)
end)

workspace:SetAttribute("WorldReady", true)
print("[Distrito Neón] listo · v" .. require(Shared.Config).Version)

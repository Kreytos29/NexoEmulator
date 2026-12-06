-- PRUEBA (spike): Hyprland anidado en una ventana, con su monitor a 200 Hz, para Waydroid + barra.
hl.monitor({ output = "", mode = "1808x1018@200", position = "0x0", scale = 1 })
hl.config({
    general = { gaps_in = 0, gaps_out = 0, border_size = 0 },
    decoration = { rounding = 0 },
    animations = { enabled = false },
    misc = { disable_hyprland_logo = true, disable_splash_rendering = true },
})

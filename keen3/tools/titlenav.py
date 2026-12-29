"""titlenav.py - get the simulated game from the title screen to a new game
(fire on the title, fire on New Game), for the test harnesses. After a game
over it first gets through the name entry and the high score screen: Return
every 40 frames ends each of them (and opens the menu from the title)."""


def through_title(m, R, limit=40000):
    def fire():
        m.ram[0x284] = 0
        m.run_frames(4)
        m.ram[0x284] = 1
        m.run_frames(4)

    m.ram[0x278], m.ram[0x284] = 15, 1
    for i in range(limit):
        if R('MAPMODE') == 1 and R('VBILOCK') == 0:
            return                           # (a Return picked New Game)
        if R('MAPMODE') == 2 and R('WINUP') == 1 and R('TTX') == 2 and R('VBILOCK') == 0:
            break                            # the main menu
        if i % 40 == 20:
            m.ram[0x2FC] = 0x0C              # Return
        m.run_frames(1)
    else:
        raise RuntimeError('title screen: timed out')
    for attempt in range(4):                 # (a window drawn on the title can look
        m.run_frames(60)                     # like the menu: then the first fire
        fire()                               # only opens the menu)
        for i in range(400):
            if R('MAPMODE') == 1:
                return
            m.run_frames(1)
    raise RuntimeError('title screen: timed out')

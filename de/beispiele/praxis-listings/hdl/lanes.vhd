library ieee;use ieee.std_logic_1164.all;
entity copy_lane is port(Clock,Reset,Enable:in std_ulogic;D:in std_ulogic_vector(7 downto 0);Q:out std_ulogic_vector(7 downto 0));end;
architecture rtl of copy_lane is signal state:std_ulogic_vector(7 downto 0):=(others=>'0');begin
Q<=state;process(Clock)begin if rising_edge(Clock)then if Reset='1' then state<=(others=>'0');elsif Enable='1' then state<=D;end if;end if;end process;end;
library ieee;use ieee.std_logic_1164.all;
entity invert_lane is port(Clock,Reset,Enable:in std_ulogic;D:in std_ulogic_vector(7 downto 0);Q:out std_ulogic_vector(7 downto 0));end;
architecture rtl of invert_lane is signal state:std_ulogic_vector(7 downto 0):=(others=>'0');begin
Q<=state;process(Clock)begin if rising_edge(Clock)then if Reset='1' then state<=(others=>'0');elsif Enable='1' then state<=not D;end if;end if;end process;end;

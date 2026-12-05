-- EX-023: illustrative VHDL source; no simulation result is implied.
library ieee;
use ieee.std_logic_1164.all;

entity pipeline_vhdl is
  port (clk   : in  std_logic;
        reset : in  std_logic;
        x     : in  std_logic_vector(7 downto 0);
        y     : out std_logic_vector(7 downto 0));
end entity;

architecture rtl of pipeline_vhdl is
  signal q : std_logic_vector(7 downto 0);
begin
  process(clk)
  begin
    if rising_edge(clk) then
      if reset = '1' then
        q <= x"00";
        y <= x"00";
      else
        q <= x xor x"FF";
        y <= q;
      end if;
    end if;
  end process;
end architecture;

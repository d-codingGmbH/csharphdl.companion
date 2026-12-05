library ieee;
use ieee.std_logic_1164.all;
library legacy;
use legacy.mask_pkg.all;

entity masked_reg is
  generic (W : positive; BIAS : natural);
  port (clk : in std_logic;
        x : in std_logic_vector(W-1 downto 0);
        y : out std_logic_vector(W-1 downto 0));
end entity;

architecture rtl of masked_reg is
begin
  process(clk) begin
    if rising_edge(clk) then y <= masked(x, BIAS); end if;
  end process;
end architecture;

architecture bypass of masked_reg is
begin
  process(clk) begin
    if rising_edge(clk) then y <= x; end if;
  end process;
end architecture;

library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity reader_fifo is
  generic (W : positive; D : positive);
  port (clk, reset, put, take : in std_logic;
        data : in unsigned(W-1 downto 0);
        result : out unsigned(W-1 downto 0);
        count : out natural range 0 to D);
end entity;

architecture rtl of reader_fifo is
  type words is array (0 to D-1) of unsigned(W-1 downto 0);
  signal bank : words;
  signal head, tail : natural range 0 to D-1 := 0;
  signal level : natural range 0 to D := 0;
  signal write_ok : boolean;
begin
  count <= level;
  write_ok <= reset = '0' and put = '1' and
              (level < D or (take = '1' and level > 0));
  write_slot : for slot in 0 to D-1 generate
    process(clk) begin
      if rising_edge(clk) then
        if write_ok and tail = slot then bank(slot) <= data; end if;
      end if;
    end process;
  end generate;


  process(clk)
    variable rd, wr : boolean;
  begin
    if rising_edge(clk) then
      if reset = '1' then
        head <= 0; tail <= 0; level <= 0;
      else
        rd := take = '1' and level > 0;
        wr := write_ok;
        if rd then
          result <= bank(head);
          head <= (head + 1) mod D;
        end if;
        if wr then
          tail <= (tail + 1) mod D;
        end if;
        if wr and not rd then level <= level + 1;
        elsif rd and not wr then level <= level - 1;
        end if;
      end if;
    end if;
  end process;
end architecture;

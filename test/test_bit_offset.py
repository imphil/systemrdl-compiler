from systemrdl.node import RegNode

from unittest_utils import RDLSourceTestCase

#===============================================================================
# FieldNode.bit_offset: position of fields within the register value
#===============================================================================
class TestBitOffset(RDLSourceTestCase):

    def compile_reg(self, top_name: str, reg_name: str) -> RegNode:
        top = self.compile(["rdl_src/bit_offset.rdl"], top_name)
        reg = top.find_by_path(f"{top_name}.{reg_name}")
        assert isinstance(reg, RegNode)
        return reg

    def get_offsets(self, reg: RegNode):
        return {f.inst_name: (f.bit_offset, f.width) for f in reg.fields()}

    def get_reset(self, reg: RegNode) -> int:
        """
        Register reset value, assembled from field resets using bit_offset
        """
        value = 0
        for field in reg.fields():
            mask = (1 << field.width) - 1
            value |= (field.get_property("reset") & mask) << field.bit_offset
        return value

    def assertResetBitsByIndex(self, reg: RegNode, expected) -> None:
        """
        Check reset bits as the spec describes them: by bit index, where in
        an msb0 register index regwidth-1 is the least significant bit.
        """
        regwidth = reg.get_property("regwidth")
        value = self.get_reset(reg)
        for index, bit in expected.items():
            weight = (regwidth - 1 - index) if reg.is_msb0_order else index
            with self.subTest(index=index):
                self.assertEqual((value >> weight) & 1, bit)

    def test_example_17_3_1_ex1(self):
        reg = self.compile_reg("example_17_3_1_ex1", "reg1")
        self.assertTrue(reg.is_msb0_order)
        self.assertEqual(self.get_offsets(reg), {"f1": (12, 8), "f2": (20, 4)})
        # "Register bit 12 is reset to a 1."
        # "reset value of bit 8 is 1, bit 9 is 0, bit 10 is 1, and bit 11 is 0"
        self.assertResetBitsByIndex(reg, {12: 1, 8: 1, 9: 0, 10: 1, 11: 0})
        self.assertEqual(self.get_reset(reg), (0x96 << 12) | (0xA << 20))

    def test_example_17_3_1_ex2(self):
        reg = self.compile_reg("example_17_3_1_ex2", "reg1")
        self.assertFalse(reg.is_msb0_order)
        self.assertEqual(self.get_offsets(reg), {"f1": (0, 8), "f2": (8, 4)})
        for field in reg.fields():
            self.assertEqual(field.bit_offset, field.low)
        # "Here register bit 0 is reset to a 0."
        # "reset value of bit 8 is 0, bit 9 is 1, bit 10 is 0, and bit 11 is 1"
        self.assertResetBitsByIndex(reg, {0: 0, 8: 0, 9: 1, 10: 0, 11: 1})
        self.assertEqual(self.get_reset(reg), 0xA96)

    def test_example_17_3_1_ex3(self):
        reg = self.compile_reg("example_17_3_1_ex3", "reg1")
        self.assertTrue(reg.is_msb0_order)
        # f1 is [24:31], the least significant bits of the register
        self.assertEqual(self.get_offsets(reg), {"f1": (0, 8), "f2": (8, 4)})
        # "Here register bit 24 is reset to a 1."
        # "reset value of bit 20 is 1, bit 21 is 0, bit 22 is 1, and bit 23 is 0"
        self.assertResetBitsByIndex(reg, {24: 1, 20: 1, 21: 0, 22: 1, 23: 0})
        self.assertEqual(self.get_reset(reg), 0xA96)

    def test_msb0_64bit(self):
        reg = self.compile_reg("msb0_64bit", "wide")
        self.assertTrue(reg.is_msb0_order)
        self.assertEqual(
            self.get_offsets(reg),
            {"a": (63, 1), "b": (56, 7), "c": (16, 16), "d": (0, 1)}
        )
        self.assertEqual(self.get_reset(reg), 0xC100_0000_8001_0001)

    def test_single_bit_fields(self):
        # Single-bit fields do not imply a bit ordering, so it is inherited
        # from the addrmap
        reg = self.compile_reg("msb0_64bit", "single_bits")
        self.assertTrue(reg.is_msb0_order)
        self.assertEqual(self.get_offsets(reg), {"a": (31, 1), "b": (0, 1)})
        self.assertEqual(self.get_reset(reg), 0x8000_0000)

        reg = self.compile_reg("lsb0_single_bits", "single_bits")
        self.assertFalse(reg.is_msb0_order)
        self.assertEqual(self.get_offsets(reg), {"a": (0, 1), "b": (31, 1)})
        self.assertEqual(self.get_reset(reg), 0x1)

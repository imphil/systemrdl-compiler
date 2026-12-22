import unittest
import os

from systemrdl import RDLCompiler, RDLCompileError, FieldNode, AddressableNode, RegNode, rdltypes
from systemrdl.importer import RDLImporter

from unittest_utils import TestPrinter

#-------------------------------------------------------------------------------
class MyImporter(RDLImporter):
    def import_file(self, path: str) -> None:
        super().import_file(path)

        my_rf = self.create_regfile_definition("my_rf")
        self.register_root_component(my_rf)

        # reg1
        reg1 = self.instantiate_reg(self.create_reg_definition(), "reg1", 0)
        self.add_child(my_rf, reg1)

        my_field_t = self.create_field_definition("my_field_t")
        self.assign_property(my_field_t, "name", "my superb field")
        f1 = self.instantiate_field(my_field_t, "f1", 0, 8)
        self.add_child(reg1, f1)
        f2 = self.instantiate_field(my_field_t, "f2", 16, 8)
        self.add_child(reg1, f2)

        f3 = self.instantiate_field(self.create_field_definition(), "f3", 8, 8)
        self.add_child(reg1, f3)

        # reg2
        my_reg_t = self.create_reg_definition("my_reg_t")
        f1 = self.instantiate_field(my_field_t, "f1", 0, 8)
        self.add_child(my_reg_t, f1)
        f2 = self.instantiate_field(my_field_t, "f2", 8, 8)
        self.add_child(my_reg_t, f2)
        f3 = self.instantiate_field(my_field_t, "f3", 16, 8)
        self.add_child(my_reg_t, f3)

        r2 = self.instantiate_reg(my_reg_t, "r2", 0x10)
        self.add_child(my_rf, r2)
        r3 = self.instantiate_reg(my_reg_t, "r3", 0x20)
        self.add_child(my_rf, r3)


        top = self.create_addrmap_definition("top")
        self.register_root_component(top)
        sub = self.instantiate_addrmap(self.create_addrmap_definition(), "sub", 0x100)
        self.add_child(top, sub)

        my_rf = self.lookup_root_component("my_rf")
        subsub = self.instantiate_regfile(my_rf, "subsub", 0)
        self.add_child(sub, subsub)

        mem = self.create_mem_definition()
        self.assign_property(mem, "memwidth", 32)
        self.add_child(
            top,
            self.instantiate_mem(mem, "my_mem", 0x400, [2], 0x100)
        )

        mem2 = self.create_mem_definition("my_mem_t")
        self.assign_property(mem2, "memwidth", 32)
        self.add_child(
            top,
            self.instantiate_mem(
                mem2,
                "my_mem2", 0x800, [2], 0x100
            )
        )


class InstNameErrorTestcaseImporter(RDLImporter):
    def import_file(self, path: str) -> None:
        super().import_file(path)

        my_rf = self.create_regfile_definition("error_testcases")
        self.register_root_component(my_rf)

        # Creates a register instance with an illegal name.
        reg1 = self.instantiate_reg(self.create_reg_definition(),
                                    "reg1.some_signal", 0)
        self.add_child(my_rf, reg1)


class TypeNameErrorTestcaseImporter(RDLImporter):

    def import_file(self, path: str) -> None:
        super().import_file(path)

        my_rf = self.create_regfile_definition("error_testcases")
        self.register_root_component(my_rf)

        # Creates a register instance with an illegal name.
        reg_t = self.create_reg_definition("illegal.type.name")

#-------------------------------------------------------------------------------
class TypeTestImporter(RDLImporter):
    def import_file(self, path: str) -> None:
        super().import_file(path)

        top = self.create_addrmap_definition("top")
        self.register_root_component(top)

        reg = self.instantiate_reg(
            self.create_reg_definition(),
            "r",
            0x0,
        )
        self.add_child(top, reg)

        field = self.instantiate_field(
            self.create_field_definition(),
            "f",
            0,
            32,
        )
        self.add_child(reg, field)

        self.assign_property(top, "udp_string", "my string")
        self.assign_property(top, "udp_string_array", ["str1", "str2", "str3"])
        self.assign_property(top, "udp_boolean", True)
        self.assign_property(top, "udp_boolean_array", [True, False, True])
        self.assign_property(top, "udp_longint", 123)
        self.assign_property(top, "udp_longint_array", [12, 34, 56])

        self.assign_property(reg, "udp_string_array", [])
        self.assign_property(reg, "udp_boolean_array", [])
        self.assign_property(reg, "udp_longint_array", [])

#-------------------------------------------------------------------------------
class Msb0Importer(RDLImporter):
    """
    Builds the same design as rdl_src/importer_msb0.rdl using msb0 fields.
    Field tuples are (name, low bit, width)
    """
    REGS = [
        ("r_ordered", 0x0, [("f1", 0, 8), ("f2", 8, 16), ("f3", 24, 8)]),
        ("r_unordered", 0x4, [("f3", 24, 8), ("f1", 0, 8), ("f2", 8, 16)]),
        ("r_single_bits", 0x8, [("f1", 0, 1), ("f2", 4, 1), ("f3", 31, 1)]),
        ("r_mixed_widths", 0xC, [("f1", 2, 4), ("f2", 16, 1)]),
    ]

    def import_file(self, path: str) -> None:
        super().import_file(path)

        top = self.create_addrmap_definition("importer_msb0")
        self.assign_property(top, "msb0", True)
        self.register_root_component(top)

        for reg_name, offset, fields in self.REGS:
            reg = self.instantiate_reg(self.create_reg_definition(), reg_name, offset)
            for name, low, width in fields:
                fld = self.instantiate_field(
                    self.create_field_definition(), name, low, width, msb0=True
                )
                self.add_child(reg, fld)
            self.add_child(top, reg)


class MixedBitOrderImporter(RDLImporter):
    def import_file(self, path: str) -> None:
        super().import_file(path)

        top = self.create_addrmap_definition("top")
        self.register_root_component(top)

        reg = self.instantiate_reg(self.create_reg_definition(), "myreg", 0)
        self.add_child(reg, self.instantiate_field(
            self.create_field_definition(), "f_msb0", 0, 8, msb0=True
        ))
        self.add_child(reg, self.instantiate_field(
            self.create_field_definition(), "f_lsb0", 8, 8
        ))
        self.add_child(top, reg)

#-------------------------------------------------------------------------------
class AliasImporter(RDLImporter):
    """
    Builds the same design as rdl_src/importer_alias.rdl
    """
    def make_reg(self, type_name, fields, **props):
        reg_t = self.create_reg_definition(type_name)
        for name, low, width in fields:
            fld_t = self.create_field_definition()
            self.assign_property(fld_t, "hw", rdltypes.AccessType.r)
            for prop, value in props.items():
                self.assign_property(fld_t, prop, value)
            fld = self.instantiate_field(fld_t, name, low, width)
            self.assign_property(fld, "reset", 0)
            self.add_child(reg_t, fld)
        return reg_t

    def import_file(self, path: str) -> None:
        super().import_file(path)

        top = self.create_addrmap_definition("importer_alias")
        self.register_root_component(top)

        both = [("a", 0, 8), ("b", 8, 8)]
        primary = self.instantiate_reg(
            self.make_reg("primary_t", both, sw=rdltypes.AccessType.rw),
            "primary", 0x0
        )
        self.add_child(top, primary)
        alias_set = self.instantiate_reg(
            self.make_reg("set_t", both, sw=rdltypes.AccessType.w, onwrite=rdltypes.OnWriteType.woset),
            "alias_set", 0x8, alias_primary=primary
        )
        self.add_child(top, alias_set)
        alias_clear = self.instantiate_reg(
            self.make_reg("clear_t", [("a", 0, 8)], sw=rdltypes.AccessType.w, onwrite=rdltypes.OnWriteType.woclr),
            "alias_clear", 0x10, alias_primary=primary
        )
        self.add_child(top, alias_clear)


class AliasWrongParentImporter(RDLImporter):
    def import_file(self, path: str) -> None:
        super().import_file(path)

        top = self.create_addrmap_definition("top")
        self.register_root_component(top)
        def make_reg():
            reg_t = self.create_reg_definition()
            self.add_child(reg_t, self.instantiate_field(self.create_field_definition(), "f", 0, 8))
            return reg_t

        primary = self.instantiate_reg(make_reg(), "primary", 0x0)
        alias = self.instantiate_reg(make_reg(), "alias_reg", 0x4, alias_primary=primary)
        # Primary has not been added to top
        self.add_child(top, alias)

#-------------------------------------------------------------------------------

class TestImporter(unittest.TestCase):
    def test_importer(self):
        rdlc = RDLCompiler()

        i = MyImporter(rdlc)
        i.import_file("asdf")
        root = rdlc.elaborate()

        nodes = []
        for node in root.descendants():
            if isinstance(node, FieldNode):
                attr = (node.low, node.high)
            elif isinstance(node, AddressableNode):
                attr = node.raw_absolute_address
            nodes.append(
                (node.get_path(), type(node).__name__, node.type_name, attr)
            )

        expected_nodes = [
            ('top', 'AddrmapNode', 'top', 0),
            ('top.sub', 'AddrmapNode', None, 0x100),
            ('top.sub.subsub', 'RegfileNode', "my_rf", 0x100),
            ('top.sub.subsub.reg1', 'RegNode', None, 0x100),
            ('top.sub.subsub.reg1.f1', 'FieldNode', 'my_field_t', (0, 7)),
            ('top.sub.subsub.reg1.f3', 'FieldNode', None, (8, 15)),
            ('top.sub.subsub.reg1.f2', 'FieldNode', 'my_field_t', (16, 23)),
            ('top.sub.subsub.r2', 'RegNode', "my_reg_t", 0x110),
            ('top.sub.subsub.r2.f1', 'FieldNode', 'my_field_t', (0, 7)),
            ('top.sub.subsub.r2.f2', 'FieldNode', 'my_field_t', (8, 15)),
            ('top.sub.subsub.r2.f3', 'FieldNode', 'my_field_t', (16, 23)),
            ('top.sub.subsub.r3', 'RegNode', "my_reg_t", 0x120),
            ('top.sub.subsub.r3.f1', 'FieldNode', 'my_field_t', (0, 7)),
            ('top.sub.subsub.r3.f2', 'FieldNode', 'my_field_t', (8, 15)),
            ('top.sub.subsub.r3.f3', 'FieldNode', 'my_field_t', (16, 23)),
            ('top.my_mem[]', 'MemNode', None, 0x400),
            ('top.my_mem2[]', 'MemNode', 'my_mem_t', 0x800),
        ]

        self.assertEqual(nodes, expected_nodes)

    def test_illegal_inst_name_import_raises_error(self):
        rdlc = RDLCompiler()
        i = InstNameErrorTestcaseImporter(rdlc)
        with self.assertRaisesRegex(ValueError, "Instance name has invalid characters: 'reg1.some_signal'"):
            i.import_file("asdf")

    def test_illegal_type_name_import_raises_error(self):
        rdlc = RDLCompiler()
        i = TypeNameErrorTestcaseImporter(rdlc)
        with self.assertRaisesRegex(ValueError, "Type name has invalid characters: 'illegal.type.name'"):
            i.import_file("asdf")


    def test_importer_types(self):
        rdlc = RDLCompiler()

        this_dir = os.path.dirname(os.path.realpath(__file__))
        rdlc.compile_file(os.path.join(this_dir, "rdl_src/incdir/importer_udps.rdl"))

        i = TypeTestImporter(rdlc)
        i.import_file("asdf")

        root = rdlc.elaborate()

        top = root.top
        self.assertEqual(top.get_property("udp_string"), "my string")
        self.assertListEqual(top.get_property("udp_string_array"), ["str1", "str2", "str3"])
        self.assertIs(top.get_property("udp_boolean"), True)
        self.assertListEqual(top.get_property("udp_boolean_array"), [True, False, True])
        self.assertEqual(top.get_property("udp_longint"), 123)
        self.assertListEqual(top.get_property("udp_longint_array"), [12, 34, 56])
        self.assertEqual(top.get_scope_path(), "")

        reg = top.get_child_by_name("r")
        self.assertListEqual(reg.get_property("udp_string_array"), [])
        self.assertListEqual(reg.get_property("udp_boolean_array"), [])
        self.assertListEqual(reg.get_property("udp_longint_array"), [])
        self.assertIsNone(reg.get_scope_path())


    def test_importer_msb0_fields(self):
        def summarize(root):
            nodes = []
            for node in root.descendants():
                if isinstance(node, RegNode):
                    attr = (node.raw_absolute_address, node.is_msb0_order)
                elif isinstance(node, FieldNode):
                    attr = (node.msb, node.lsb, node.low, node.high, node.width)
                else:
                    attr = None
                nodes.append((node.get_path(), type(node).__name__, attr))
            return nodes

        this_dir = os.path.dirname(os.path.realpath(__file__))
        rdlc = RDLCompiler()
        rdlc.compile_file(os.path.join(this_dir, "rdl_src/importer_msb0.rdl"))
        expected = summarize(rdlc.elaborate("importer_msb0"))

        rdlc = RDLCompiler()
        i = Msb0Importer(rdlc)
        i.import_file("asdf")
        imported = summarize(rdlc.elaborate("importer_msb0"))

        self.assertEqual(imported, expected)

        # Spot-check that the fields really are [low:high], sorted by low bit
        self.assertIn(
            ("importer_msb0.r_unordered.f1", "FieldNode", (0, 7, 0, 7, 8)),
            imported
        )
        self.assertEqual(
            [path for path, _, _ in imported if path.startswith("importer_msb0.r_unordered.")],
            ["importer_msb0.r_unordered.f1", "importer_msb0.r_unordered.f2", "importer_msb0.r_unordered.f3"]
        )
        self.assertIn(
            ("importer_msb0.r_ordered", "RegNode", (0x0, True)),
            imported
        )

    def test_importer_mixed_bit_order_error(self):
        rdlc = RDLCompiler(message_printer=TestPrinter())
        i = MixedBitOrderImporter(rdlc)
        i.import_file("asdf")
        with self.assertLogs() as cm:
            with self.assertRaises(RDLCompileError):
                rdlc.elaborate()
        self.assertTrue(any(
            "Both the [low:high] (field 'f_msb0') and [high:low] (field 'f_lsb0')" in r.getMessage()
            for r in cm.records
        ))

    def test_importer_alias_regs(self):
        def summarize(root):
            nodes = []
            for reg in root.top.registers():
                assert isinstance(reg, RegNode)
                primary = reg.alias_primary.inst_name if reg.is_alias else None
                aliases = [a.inst_name for a in reg.aliases()]
                fields = [
                    (f.inst_name, f.low, f.high, f.get_property("sw"),
                     f.get_property("onwrite"), f.get_property("hw"))
                    for f in reg.fields()
                ]
                nodes.append((reg.inst_name, reg.absolute_address, primary, aliases, fields))
            return nodes

        this_dir = os.path.dirname(os.path.realpath(__file__))
        rdlc = RDLCompiler()
        rdlc.compile_file(os.path.join(this_dir, "rdl_src/importer_alias.rdl"))
        expected = summarize(rdlc.elaborate("importer_alias"))

        rdlc = RDLCompiler()
        AliasImporter(rdlc).import_file("asdf")
        imported = summarize(rdlc.elaborate("importer_alias"))

        self.assertEqual(imported, expected)
        self.assertEqual(imported[0][3], ["alias_set", "alias_clear"])
        self.assertEqual(imported[2][2], "primary")

    def test_importer_alias_primary_not_in_parent(self):
        rdlc = RDLCompiler()
        i = AliasWrongParentImporter(rdlc)
        with self.assertRaisesRegex(ValueError, "Primary register of alias 'alias_reg' must be added to the same parent first"):
            i.import_file("asdf")

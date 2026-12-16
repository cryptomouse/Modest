target datalayout = "e-m:o-i64:64-i128:128-n32:64-S128"
target triple = "arm64-apple-macosx27.2.0"

%Unit = type i1
%Bool = type i1
%Byte = type i8
%Word8 = type i8
%Word16 = type i16
%Word32 = type i32
%Word64 = type i64
%Word128 = type i128
%Char8 = type i8
%Char16 = type i16
%Char32 = type i32
%Int8 = type i8
%Int16 = type i16
%Int32 = type i32
%Int64 = type i64
%Int128 = type i128
%Nat8 = type i8
%Nat16 = type i16
%Nat32 = type i32
%Nat64 = type i64
%Nat128 = type i128
%Float16 = type half
%Float32 = type float
%Float64 = type double
%Fixed32 = type i32
%Fixed64 = type i64
%Size = type i64
%Str8 = type [0 x %Char8]
%Str16 = type [0 x %Char16]
%Str32 = type [0 x %Char32]
%__VA_List = type ptr

declare void @llvm.memcpy.p0.p0.i32(ptr, ptr, i32, i1)
declare void @llvm.memmove.p0.p0.i32(ptr, ptr, i32, i1)
declare void @llvm.memset.p0.i32(ptr, i8, i32, i1)
declare ptr @llvm.stacksave()
declare void @llvm.stackrestore(ptr)

; MODULE: main

; -- print includes --
; from included ctypes64
%Str = type %Str8
%Char = type %Char8
%ConstChar = type %Char
%SignedChar = type %Int8
%UnsignedChar = type %Nat8
%Short = type %Int16
%UnsignedShort = type %Nat16
%Int = type %Int32
%UnsignedInt = type %Nat32
%LongInt = type %Int64
%UnsignedLongInt = type %Nat64
%Long = type %Int64
%UnsignedLong = type %Nat64
%LongLong = type %Int64
%UnsignedLongLong = type %Nat64
%LongLongInt = type %Int64
%UnsignedLongLongInt = type %Nat64
%Float = type %Float32
%Double = type %Float64
%LongDouble = type %Float64
%SizeT = type %UnsignedLongInt
%SSizeT = type %LongInt
%IntPtrT = type %Nat64
%PtrDiffT = type %Int64
%OffT = type %Int64
%USecondsT = type %Nat32
%PIDT = type %Int32
%UIDT = type %Nat32
%GIDT = type %Nat32
; from included stdlib
declare void @abort()
declare %Int @abs(%Int %x)
declare %Int @atexit(ptr %x)
declare %Double @atof(ptr %nptr)
declare %Int @atoi(ptr %nptr)
declare %LongInt @atol(ptr %nptr)
declare ptr @calloc(%SizeT %num, %SizeT %size)
declare void @exit(%Int %x)
declare void @free(ptr %ptr)
declare ptr @getenv(ptr %name)
declare %LongInt @labs(%LongInt %x)
declare ptr @secure_getenv(ptr %name)
declare ptr @malloc(%SizeT %size)
declare %Int @system(ptr %string)
; from included stdio
%FILE = type opaque
%FposT = type %Nat8
%CharStr = type %Str
%ConstCharStr = type %CharStr
declare %Int @fclose(ptr %f)
declare %Int @feof(ptr %f)
declare %Int @ferror(ptr %f)
declare %Int @fflush(ptr %f)
declare %Int @fgetpos(ptr %f, ptr %pos)
declare ptr @fopen(ptr %fname, ptr %mode)
declare %SizeT @fread(ptr %buf, %SizeT %size, %SizeT %count, ptr %f)
declare %SizeT @fwrite(ptr %buf, %SizeT %size, %SizeT %count, ptr %f)
declare ptr @freopen(ptr %fname, ptr %mode, ptr %f)
declare %Int @fseek(ptr %f, %LongInt %offset, %Int %whence)
declare %Int @fsetpos(ptr %f, ptr %pos)
declare %LongInt @ftell(ptr %f)
declare %Int @remove(ptr %fname)
declare %Int @rename(ptr %old_filename, ptr %new_filename)
declare void @rewind(ptr %f)
declare void @setbuf(ptr %f, ptr %buf)
declare %Int @setvbuf(ptr %f, ptr %buf, %Int %mode, %SizeT %size)
declare ptr @tmpfile()
declare ptr @tmpnam(ptr %str)
declare %Int @printf(ptr %str, ...)
declare %Int @scanf(ptr %str, ...)
declare %Int @fprintf(ptr %f, ptr %format, ...)
declare %Int @fscanf(ptr %f, ptr %format, ...)
declare %Int @sscanf(ptr %buf, ptr %format, ...)
declare %Int @sprintf(ptr %buf, ptr %format, ...)
declare %Int @snprintf(ptr %buf, %SizeT %size, ptr %format, ...)
declare %Int @vfprintf(ptr %f, ptr %format, %__VA_List %args)
declare %Int @vprintf(ptr %format, %__VA_List %args)
declare %Int @vsprintf(ptr %str, ptr %format, %__VA_List %args)
declare %Int @vsnprintf(ptr %str, %SizeT %n, ptr %format, %__VA_List %args)
declare %Int @__vsnprintf_chk(ptr %dest, %SizeT %len, %Int %flags, %SizeT %dstlen, ptr %format, %__VA_List %arg)
declare %Int @fgetc(ptr %f)
declare %Int @fputc(%Int %char, ptr %f)
declare ptr @fgets(ptr %str, %Int %n, ptr %f)
declare %Int @fputs(ptr %str, ptr %f)
declare %Int @getc(ptr %f)
declare %Int @getchar()
declare %Int @putc(%Int %char, ptr %f)
declare %Int @putchar(%Int %char)
declare %Int @puts(ptr %str)
declare %Int @ungetc(%Int %char, ptr %f)
declare void @perror(ptr %str)
; -- end print includes --
; -- print imports 'main' --

; from import "builtin"

; end from import "builtin"

; from import "list"
%list_Node = type {
	ptr,
	ptr,
	ptr
}

%list_List = type {
	ptr,
	ptr,
	%Nat32
}

declare ptr @list_create()
declare %Nat32 @list_size_get(ptr %list)
declare ptr @list_first_node_get(ptr %list)
declare ptr @list_last_node_get(ptr %list)
declare ptr @list_node_first(ptr %list, ptr %new_node)
declare ptr @list_node_create()
declare ptr @list_node_next_get(ptr %node)
declare ptr @list_node_prev_get(ptr %node)
declare ptr @list_node_data_get(ptr %node)
declare void @list_node_insert_right(ptr %left, ptr %new_right)
declare ptr @list_node_get(ptr %list, %Int32 %pos)
declare ptr @list_node_insert(ptr %list, %Int32 %pos, ptr %new_node)
declare ptr @list_node_append(ptr %list, ptr %new_node)
declare ptr @list_insert(ptr %list, %Int32 %pos, ptr %data)
declare ptr @list_append(ptr %list, ptr %data)

; end from import "list"
; -- end print imports 'main' --
; -- strings --
@.str1 = private constant [21 x i8] [i8 108, i8 105, i8 115, i8 116, i8 95, i8 112, i8 114, i8 105, i8 110, i8 116, i8 95, i8 102, i8 111, i8 114, i8 119, i8 97, i8 114, i8 100, i8 58, i8 10, i8 0]
@.str2 = private constant [8 x i8] [i8 118, i8 32, i8 61, i8 32, i8 37, i8 117, i8 10, i8 0]
@.str3 = private constant [22 x i8] [i8 108, i8 105, i8 115, i8 116, i8 95, i8 112, i8 114, i8 105, i8 110, i8 116, i8 95, i8 98, i8 97, i8 99, i8 107, i8 119, i8 97, i8 114, i8 100, i8 58, i8 10, i8 0]
@.str4 = private constant [8 x i8] [i8 118, i8 32, i8 61, i8 32, i8 37, i8 117, i8 10, i8 0]
@.str5 = private constant [21 x i8] [i8 108, i8 105, i8 110, i8 107, i8 101, i8 100, i8 32, i8 108, i8 105, i8 115, i8 116, i8 32, i8 101, i8 120, i8 97, i8 109, i8 112, i8 108, i8 101, i8 10, i8 0]
@.str6 = private constant [26 x i8] [i8 101, i8 114, i8 114, i8 111, i8 114, i8 58, i8 32, i8 99, i8 97, i8 110, i8 110, i8 111, i8 116, i8 32, i8 99, i8 114, i8 101, i8 97, i8 116, i8 101, i8 32, i8 108, i8 105, i8 115, i8 116, i8 0]
@.str7 = private constant [22 x i8] [i8 108, i8 105, i8 110, i8 107, i8 101, i8 100, i8 32, i8 108, i8 105, i8 115, i8 116, i8 32, i8 115, i8 105, i8 122, i8 101, i8 58, i8 32, i8 37, i8 117, i8 10, i8 0]
@.str8 = private constant [30 x i8] [i8 10, i8 108, i8 105, i8 115, i8 116, i8 46, i8 110, i8 111, i8 100, i8 101, i8 95, i8 103, i8 101, i8 116, i8 40, i8 108, i8 105, i8 115, i8 116, i8 44, i8 32, i8 110, i8 41, i8 32, i8 116, i8 101, i8 115, i8 116, i8 10, i8 0]
@.str9 = private constant [19 x i8] [i8 110, i8 111, i8 100, i8 101, i8 32, i8 37, i8 105, i8 32, i8 110, i8 111, i8 116, i8 32, i8 101, i8 120, i8 105, i8 115, i8 116, i8 10, i8 0]
@.str10 = private constant [15 x i8] [i8 108, i8 105, i8 115, i8 116, i8 40, i8 37, i8 105, i8 41, i8 32, i8 61, i8 32, i8 37, i8 105, i8 10, i8 0]
@.str11 = private constant [43 x i8] [i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 10, i8 0]
@.str12 = private constant [19 x i8] [i8 110, i8 111, i8 100, i8 101, i8 32, i8 37, i8 105, i8 32, i8 110, i8 111, i8 116, i8 32, i8 101, i8 120, i8 105, i8 115, i8 116, i8 10, i8 0]
@.str13 = private constant [15 x i8] [i8 108, i8 105, i8 115, i8 116, i8 40, i8 37, i8 105, i8 41, i8 32, i8 61, i8 32, i8 37, i8 105, i8 10, i8 0]
@.str14 = private constant [43 x i8] [i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 45, i8 10, i8 0]
; -- endstrings --
define internal void @nat32_list_insert(ptr %lst, %Nat32 %x) {
	%p_nat32 = call ptr @malloc(%SizeT 4)
	store %Nat32 %x, ptr %p_nat32
	%1 = call ptr @list_append(ptr %lst, ptr %p_nat32)
	ret void
}

define internal void @list_print_forward(ptr %lst) {
	%pn = alloca ptr, align 8
	%1 = call %Int (ptr, ...) @printf(ptr @.str1)
	%2 = call ptr @list_first_node_get(ptr %lst)
	store ptr %2, ptr %pn
; while_1
	br label %3
3:
	; again_1
	%4 = load ptr, ptr %pn
	%5 = icmp ne ptr %4, null
	br %Bool %5, label %6, label %12
6:
	; body_1
	%7 = load ptr, ptr %pn
	%x = call ptr @list_node_data_get(ptr %7)
	%8 = load %Nat32, ptr %x
	%9 = call %Int (ptr, ...) @printf(ptr @.str2, %Nat32 %8)
	%10 = load ptr, ptr %pn
	%11 = call ptr @list_node_next_get(ptr %10)
	store ptr %11, ptr %pn
	br label %3
12:
	; break_1
	ret void
}

define internal void @list_print_backward(ptr %lst) {
	%pn = alloca ptr, align 8
	%1 = call %Int (ptr, ...) @printf(ptr @.str3)
	%2 = call ptr @list_last_node_get(ptr %lst)
	store ptr %2, ptr %pn
; while_1
	br label %3
3:
	; again_1
	%4 = load ptr, ptr %pn
	%5 = icmp ne ptr %4, null
	br %Bool %5, label %6, label %12
6:
	; body_1
	%7 = load ptr, ptr %pn
	%x = call ptr @list_node_data_get(ptr %7)
	%8 = load %Nat32, ptr %x
	%9 = call %Int (ptr, ...) @printf(ptr @.str4, %Nat32 %8)
	%10 = load ptr, ptr %pn
	%11 = call ptr @list_node_prev_get(ptr %10)
	store ptr %11, ptr %pn
	br label %3
12:
	; break_1
	ret void
}

define %Int @main() {
	%i = alloca %Int32, align 4
	%1 = call %Int (ptr, ...) @printf(ptr @.str5)
	%list0 = call ptr @list_create()

	;list0.size  // access to private field of record
; if_0
	%2 = icmp eq ptr %list0, null
	br %Bool %2, label %3, label %6
3:
	; then_0
	%4 = call %Int (ptr, ...) @printf(ptr @.str6)
	ret %Int 1
5:
	br label %6
6:
	; endif_0
	call void @nat32_list_insert(ptr %list0, %Nat32 0)
	call void @nat32_list_insert(ptr %list0, %Nat32 10)
	call void @nat32_list_insert(ptr %list0, %Nat32 20)
	call void @nat32_list_insert(ptr %list0, %Nat32 30)
	call void @nat32_list_insert(ptr %list0, %Nat32 40)
	call void @nat32_list_insert(ptr %list0, %Nat32 50)
	call void @nat32_list_insert(ptr %list0, %Nat32 60)
	call void @nat32_list_insert(ptr %list0, %Nat32 70)
	call void @nat32_list_insert(ptr %list0, %Nat32 80)
	call void @nat32_list_insert(ptr %list0, %Nat32 90)
	call void @nat32_list_insert(ptr %list0, %Nat32 100)
	%list_size = call %Nat32 @list_size_get(ptr %list0)
	%7 = call %Int (ptr, ...) @printf(ptr @.str7, %Nat32 %list_size)
	call void @list_print_forward(ptr %list0)
	call void @list_print_backward(ptr %list0)
	%8 = call %Int (ptr, ...) @printf(ptr @.str8)
	store %Int32 0, ptr %i
; while_1
	br label %9
9:
	; again_1
	%10 = load %Int32, ptr %i
	%11 = icmp sge %Int32 %10, -12
	br %Bool %11, label %12, label %27
12:
	; body_1
	%13 = load %Int32, ptr %i
	%node = call ptr @list_node_get(ptr %list0, %Int32 %13)
; if_1
	%14 = icmp eq ptr %node, null
	br %Bool %14, label %15, label %21
15:
	; then_1
	%16 = load %Int32, ptr %i
	%17 = call %Int (ptr, ...) @printf(ptr @.str9, %Int32 %16)
	%18 = load %Int32, ptr %i
	%19 = sub %Int32 %18, 1
	store %Int32 %19, ptr %i
	br label %9
20:
	br label %21
21:
	; endif_1
	%px = call ptr @list_node_data_get(ptr %node)
	%22 = load %Int32, ptr %i
	%23 = load %Nat32, ptr %px
	%24 = call %Int (ptr, ...) @printf(ptr @.str10, %Int32 %22, %Nat32 %23)
	%25 = load %Int32, ptr %i
	%26 = sub %Int32 %25, 1
	store %Int32 %26, ptr %i
	br label %9
27:
	; break_1
	%28 = call %Int (ptr, ...) @printf(ptr @.str11)
	store %Int32 0, ptr %i
; while_2
	br label %29
29:
	; again_2
	%30 = load %Int32, ptr %i
	%31 = icmp sle %Int32 %30, 12
	br %Bool %31, label %32, label %47
32:
	; body_2
	%33 = load %Int32, ptr %i
	%node.2 = call ptr @list_node_get(ptr %list0, %Int32 %33)
; if_2
	%34 = icmp eq ptr %node.2, null
	br %Bool %34, label %35, label %41
35:
	; then_2
	%36 = load %Int32, ptr %i
	%37 = call %Int (ptr, ...) @printf(ptr @.str12, %Int32 %36)
	%38 = load %Int32, ptr %i
	%39 = add %Int32 %38, 1
	store %Int32 %39, ptr %i
	br label %29
40:
	br label %41
41:
	; endif_2
	%px.2 = call ptr @list_node_data_get(ptr %node.2)
	%42 = load %Int32, ptr %i
	%43 = load %Nat32, ptr %px.2
	%44 = call %Int (ptr, ...) @printf(ptr @.str13, %Int32 %42, %Nat32 %43)
	%45 = load %Int32, ptr %i
	%46 = add %Int32 %45, 1
	store %Int32 %46, ptr %i
	br label %29
47:
	; break_2
	%48 = call %Int (ptr, ...) @printf(ptr @.str14)
	%p_nat32 = call ptr @malloc(%SizeT 4)
	store %Nat32 1234, ptr %p_nat32
	%49 = call ptr @list_insert(ptr %list0, %Int32 4, ptr %p_nat32)
	call void @list_print_forward(ptr %list0)
	ret %Int 0
}

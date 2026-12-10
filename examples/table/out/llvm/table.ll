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

; MODULE: table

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
; from included string
declare ptr @memset(ptr %mem, %Int %c, %SizeT %n)
declare ptr @memcpy(ptr %dst, ptr %src, %SizeT %len)
declare ptr @memmove(ptr %dst, ptr %src, %SizeT %n)
declare %Int @memcmp(ptr %p0, ptr %p1, %SizeT %num)
declare %SizeT @strlen(ptr %s)
declare %Int @strcmp(ptr %s1, ptr %s2)
declare %Int @strncmp(ptr %s1, ptr %s2, %SizeT %n)
declare ptr @strcpy(ptr %dst, ptr %src)
declare ptr @strncpy(ptr %dst, ptr %src, %SizeT %n)
declare ptr @strcat(ptr %s1, ptr %s2)
declare ptr @strncat(ptr %s1, ptr %s2, %SizeT %n)
declare ptr @strerror(%Int %error)
declare %SizeT @strcspn(ptr %str1, ptr %str2)
; -- end print includes --
; -- print imports 'table' --

; from import "builtin"

; end from import "builtin"
; -- end print imports 'table' --
; -- strings --
@.str1 = private constant [2 x i8] [i8 124, i8 0]
@.str2 = private constant [4 x i8] [i8 32, i8 37, i8 115, i8 0]
@.str3 = private constant [2 x i8] [i8 32, i8 0]
@.str4 = private constant [3 x i8] [i8 124, i8 10, i8 0]
@.str5 = private constant [2 x i8] [i8 43, i8 0]
@.str6 = private constant [2 x i8] [i8 45, i8 0]
@.str7 = private constant [3 x i8] [i8 43, i8 10, i8 0]
; -- endstrings --
%table_Row = type [0 x ptr]
%table_Table = type {
	ptr,
	ptr,
	%Nat32,
	%Nat32,
	%Bool
}

define void @table_print(ptr %table) {
	%i = alloca %Nat32, align 4
	%j = alloca %Nat32, align 4
	%.tmp3 = alloca ptr
	%.tmp4 = alloca ptr
	%.tmp5 = alloca ptr
	%.tmp6 = alloca ptr
	%.tmp7 = alloca ptr
	store %Nat32 0, ptr %i
	store %Nat32 0, ptr %j
	%1 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 2
	%2 = load %Nat32, ptr %1
	%3 = zext %Nat32 %2 to %Size
	%4 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%5 = load %Nat32, ptr %4
	%6 = zext %Nat32 %5 to %Size
	%7 = mul %Size 1, 1
	%8 = mul %Size %6, 1
	%9 = mul %Size %6, 8
	%10 = mul %Size %3, %8
	%11 = mul %Size %3, %9
	%12 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 1
	%13 = load ptr, ptr %12
	%14 = mul %Size 1, 1
	%15 = mul %Size %6, 1
	%16 = mul %Size %6, 8
	%17 = mul %Size %3, %15
	%18 = mul %Size %3, %16
	%19 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%20 = load %Nat32, ptr %19
	%21 = zext %Nat32 %20 to %Size
	%22 = mul %Size %21, 1
	%23 = mul %Size %21, 4
	%24 = alloca %Nat32, %Size %22, align 4
	%25 = mul %Size %21, 1
	%26 = mul %Size %21, 4
	%27 = trunc %Size %26 to %Nat32
	call void (ptr, i8, i32, i1) @llvm.memset.p0.i32(ptr %24, i8 0, %Nat32 %27, i1 0)

	;
	; calculate max length (in chars) of column
	;
; if_0
	%28 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 0
	%29 = load ptr, ptr %28
	%30 = icmp ne ptr %29, null
	br %Bool %30, label %31, label %67
31:
	; then_0
	store %Nat32 0, ptr %i
; while_1
	br label %32
32:
	; again_1
	%33 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%34 = load %Nat32, ptr %i
	%35 = load %Nat32, ptr %33
	%36 = icmp ult %Nat32 %34, %35
	br %Bool %36, label %37, label %66
37:
	; body_1
	%38 = call ptr @llvm.stacksave()
	store ptr %38, ptr %.tmp3
	%39 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 0
	%40 = load ptr, ptr %39
	%41 = load %Nat32, ptr %i
	%42 = bitcast %Nat32 %41 to %Nat32
	%43 = getelementptr %table_Row, ptr %40, %Int32 0, %Nat32 %42
	%44 = load ptr, ptr %43
	%45 = call %SizeT @strlen(ptr %44)
	%46 = trunc %SizeT %45 to %Nat32
; if_1
	%47 = load %Nat32, ptr %i
	%48 = zext %Nat32 %47 to %Size
	%49 = mul %Size %48, 1
	%50 = add %Size 0, %49
	%51 = trunc %Size %50 to %Nat32
	%52 = getelementptr %Nat32, ptr %24, %Nat32 %51
	%53 = load %Nat32, ptr %52
	%54 = icmp ugt %Nat32 %46, %53
	br %Bool %54, label %55, label %62
55:
	; then_1
	%56 = load %Nat32, ptr %i
	%57 = zext %Nat32 %56 to %Size
	%58 = mul %Size %57, 1
	%59 = add %Size 0, %58
	%60 = trunc %Size %59 to %Nat32
	%61 = getelementptr %Nat32, ptr %24, %Nat32 %60
	store %Nat32 %46, ptr %61
	br label %62
62:
	; endif_1
	%63 = load %Nat32, ptr %i
	%64 = add %Nat32 %63, 1
	store %Nat32 %64, ptr %i
	%65 = load ptr, ptr %.tmp3
	call void @llvm.stackrestore(ptr %65)
	br label %32
66:
	; break_1
	br label %67
67:
	; endif_0
	store %Nat32 0, ptr %i
; while_2
	br label %68
68:
	; again_2
	%69 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 2
	%70 = load %Nat32, ptr %i
	%71 = load %Nat32, ptr %69
	%72 = icmp ult %Nat32 %70, %71
	br %Bool %72, label %73, label %122
73:
	; body_2
	%74 = call ptr @llvm.stacksave()
	store ptr %74, ptr %.tmp4
	store %Nat32 0, ptr %j
; while_3
	br label %75
75:
	; again_3
	%76 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%77 = load %Nat32, ptr %j
	%78 = load %Nat32, ptr %76
	%79 = icmp ult %Nat32 %77, %78
	br %Bool %79, label %80, label %118
80:
	; body_3
	%81 = call ptr @llvm.stacksave()
	store ptr %81, ptr %.tmp5
	%82 = load %Nat32, ptr %i
	%83 = load %Nat32, ptr %j
	%84 = zext %Nat32 %82 to %Size
	%85 = mul %Size 1, 1
	%86 = mul %Size %6, 1
	%87 = mul %Size %6, 8
	%88 = mul %Size %84, %86
	%89 = add %Size 0, %88
	%90 = zext %Nat32 %83 to %Size
	%91 = mul %Size 1, 1
	%92 = mul %Size %90, 1
	%93 = add %Size %89, %92
	%94 = trunc %Size %93 to %Nat32
	%95 = getelementptr ptr, ptr %13, %Nat32 %94
	%96 = load ptr, ptr %95
	%97 = call %SizeT @strlen(ptr %96)
	%98 = trunc %SizeT %97 to %Nat32
; if_2
	%99 = load %Nat32, ptr %j
	%100 = zext %Nat32 %99 to %Size
	%101 = mul %Size %100, 1
	%102 = add %Size 0, %101
	%103 = trunc %Size %102 to %Nat32
	%104 = getelementptr %Nat32, ptr %24, %Nat32 %103
	%105 = load %Nat32, ptr %104
	%106 = icmp ugt %Nat32 %98, %105
	br %Bool %106, label %107, label %114
107:
	; then_2
	%108 = load %Nat32, ptr %j
	%109 = zext %Nat32 %108 to %Size
	%110 = mul %Size %109, 1
	%111 = add %Size 0, %110
	%112 = trunc %Size %111 to %Nat32
	%113 = getelementptr %Nat32, ptr %24, %Nat32 %112
	store %Nat32 %98, ptr %113
	br label %114
114:
	; endif_2
	%115 = load %Nat32, ptr %j
	%116 = add %Nat32 %115, 1
	store %Nat32 %116, ptr %j
	%117 = load ptr, ptr %.tmp5
	call void @llvm.stackrestore(ptr %117)
	br label %75
118:
	; break_3
	%119 = load %Nat32, ptr %i
	%120 = add %Nat32 %119, 1
	store %Nat32 %120, ptr %i
	%121 = load ptr, ptr %.tmp4
	call void @llvm.stackrestore(ptr %121)
	br label %68
122:
	; break_2
	store %Nat32 0, ptr %i
; while_4
	br label %123
123:
	; again_4
	%124 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%125 = load %Nat32, ptr %i
	%126 = load %Nat32, ptr %124
	%127 = icmp ult %Nat32 %125, %126
	br %Bool %127, label %128, label %147
128:
	; body_4
	%129 = call ptr @llvm.stacksave()
	store ptr %129, ptr %.tmp6
	%130 = load %Nat32, ptr %i
	%131 = zext %Nat32 %130 to %Size
	%132 = mul %Size %131, 1
	%133 = add %Size 0, %132
	%134 = trunc %Size %133 to %Nat32
	%135 = getelementptr %Nat32, ptr %24, %Nat32 %134
	%136 = load %Nat32, ptr %i
	%137 = zext %Nat32 %136 to %Size
	%138 = mul %Size %137, 1
	%139 = add %Size 0, %138
	%140 = trunc %Size %139 to %Nat32
	%141 = getelementptr %Nat32, ptr %24, %Nat32 %140
	%142 = load %Nat32, ptr %141
	%143 = add %Nat32 %142, 2
	store %Nat32 %143, ptr %135
	%144 = load %Nat32, ptr %i
	%145 = add %Nat32 %144, 1
	store %Nat32 %145, ptr %i
	%146 = load ptr, ptr %.tmp6
	call void @llvm.stackrestore(ptr %146)
	br label %123
147:
	; break_4

	;
	; print table
	;
	%148 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%149 = load %Nat32, ptr %148
	call void @separator(ptr %24, %Nat32 %149)
; if_3
	%150 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 0
	%151 = load ptr, ptr %150
	%152 = icmp ne ptr %151, null
	br %Bool %152, label %153, label %160
153:
	; then_3
	%154 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 0
	%155 = load ptr, ptr %154
	%156 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%157 = load %Nat32, ptr %156
	call void @printRow(ptr %155, ptr %24, %Nat32 %157)
	%158 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%159 = load %Nat32, ptr %158
	call void @separator(ptr %24, %Nat32 %159)
	br label %160
160:
	; endif_3
	store %Nat32 0, ptr %i
; while_5
	br label %161
161:
	; again_5
	%162 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 2
	%163 = load %Nat32, ptr %i
	%164 = load %Nat32, ptr %162
	%165 = icmp ult %Nat32 %163, %164
	br %Bool %165, label %166, label %194
166:
	; body_5
	%167 = call ptr @llvm.stacksave()
	store ptr %167, ptr %.tmp7
	%168 = load %Nat32, ptr %i
	%169 = zext %Nat32 %168 to %Size
	%170 = mul %Size 1, 1
	%171 = mul %Size %6, 1
	%172 = mul %Size %6, 8
	%173 = mul %Size %169, %171
	%174 = add %Size 0, %173
	%175 = trunc %Size %174 to %Nat32
	%176 = getelementptr ptr, ptr %13, %Nat32 %175
	%177 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%178 = load %Nat32, ptr %177
	call void @printRow(ptr %176, ptr %24, %Nat32 %178)
; if_4
	%179 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 4
	%180 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 2
	%181 = load %Nat32, ptr %180
	%182 = sub %Nat32 %181, 1
	%183 = load %Nat32, ptr %i
	%184 = icmp ult %Nat32 %183, %182
	%185 = load %Bool, ptr %179
	%186 = and %Bool %185, %184
	br %Bool %186, label %187, label %190
187:
	; then_4
	%188 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%189 = load %Nat32, ptr %188
	call void @separator(ptr %24, %Nat32 %189)
	br label %190
190:
	; endif_4
	%191 = load %Nat32, ptr %i
	%192 = add %Nat32 %191, 1
	store %Nat32 %192, ptr %i
	%193 = load ptr, ptr %.tmp7
	call void @llvm.stackrestore(ptr %193)
	br label %161
194:
	; break_5
	%195 = getelementptr %table_Table, ptr %table, %Int32 0, %Int32 3
	%196 = load %Nat32, ptr %195
	call void @separator(ptr %24, %Nat32 %196)
	ret void
}

define internal void @printRow(ptr %raw_row, ptr %sz, %Nat32 %nCols) {
	%j = alloca %Nat32, align 4
	%.tmp2 = alloca ptr
	%len = alloca %Nat32, align 4
	%k = alloca %Nat32, align 4
	%.tmp5 = alloca ptr
	%1 = zext %Nat32 %nCols to %Size
	%2 = mul %Size 1, 1
	%3 = mul %Size %1, 1
	%4 = mul %Size %1, 8
	%5 = mul %Size 1, 1
	%6 = mul %Size %1, 1
	%7 = mul %Size %1, 8
	store %Nat32 0, ptr %j
; while_1
	br label %8
8:
	; again_1
	%9 = load %Nat32, ptr %j
	%10 = icmp ult %Nat32 %9, %nCols
	br %Bool %10, label %11, label %51
11:
	; body_1
	%12 = call ptr @llvm.stacksave()
	store ptr %12, ptr %.tmp2
	%13 = call %Int (ptr, ...) @printf(ptr @.str1)
	%14 = load %Nat32, ptr %j
	%15 = zext %Nat32 %14 to %Size
	%16 = mul %Size 1, 1
	%17 = mul %Size %15, 1
	%18 = add %Size 0, %17
	%19 = trunc %Size %18 to %Nat32
	%20 = getelementptr ptr, ptr %raw_row, %Nat32 %19
	%21 = load ptr, ptr %20
	%22 = call %SizeT @strlen(ptr %21)
	%23 = trunc %SizeT %22 to %Nat32
	store %Nat32 %23, ptr %len
; if_0
	%24 = getelementptr %Str8, ptr %21, %Int32 0, %Int32 0
	%25 = load %Char8, ptr %24
	%26 = icmp ne %Char8 %25, 0
	br %Bool %26, label %27, label %31
27:
	; then_0
	%28 = load %Nat32, ptr %len
	%29 = add %Nat32 %28, 1
	store %Nat32 %29, ptr %len
	%30 = call %Int (ptr, ...) @printf(ptr @.str2, ptr %21)
	br label %31
31:
	; endif_0
	store %Nat32 0, ptr %k
; while_2
	br label %32
32:
	; again_2
	%33 = load %Nat32, ptr %j
	%34 = bitcast %Nat32 %33 to %Nat32
	%35 = getelementptr [0 x %Nat32], ptr %sz, %Int32 0, %Nat32 %34
	%36 = load %Nat32, ptr %35
	%37 = load %Nat32, ptr %len
	%38 = sub %Nat32 %36, %37
	%39 = load %Nat32, ptr %k
	%40 = icmp ult %Nat32 %39, %38
	br %Bool %40, label %41, label %47
41:
	; body_2
	%42 = call ptr @llvm.stacksave()
	store ptr %42, ptr %.tmp5
	%43 = call %Int (ptr, ...) @printf(ptr @.str3)
	%44 = load %Nat32, ptr %k
	%45 = add %Nat32 %44, 1
	store %Nat32 %45, ptr %k
	%46 = load ptr, ptr %.tmp5
	call void @llvm.stackrestore(ptr %46)
	br label %32
47:
	; break_2
	%48 = load %Nat32, ptr %j
	%49 = add %Nat32 %48, 1
	store %Nat32 %49, ptr %j
	%50 = load ptr, ptr %.tmp2
	call void @llvm.stackrestore(ptr %50)
	br label %8
51:
	; break_1
	%52 = call %Int (ptr, ...) @printf(ptr @.str4)
	ret void
}

define internal void @separator(ptr %sz, %Nat32 %n) {
	%i = alloca %Nat32, align 4
	%j = alloca %Nat32, align 4
	store %Nat32 0, ptr %i
; while_1
	br label %1
1:
	; again_1
	%2 = load %Nat32, ptr %i
	%3 = icmp ult %Nat32 %2, %n
	br %Bool %3, label %4, label %20
4:
	; body_1
	%5 = call %Int (ptr, ...) @printf(ptr @.str5)
	store %Nat32 0, ptr %j
; while_2
	br label %6
6:
	; again_2
	%7 = load %Nat32, ptr %i
	%8 = bitcast %Nat32 %7 to %Nat32
	%9 = getelementptr [0 x %Nat32], ptr %sz, %Int32 0, %Nat32 %8
	%10 = load %Nat32, ptr %j
	%11 = load %Nat32, ptr %9
	%12 = icmp ult %Nat32 %10, %11
	br %Bool %12, label %13, label %17
13:
	; body_2
	%14 = call %Int (ptr, ...) @printf(ptr @.str6)
	%15 = load %Nat32, ptr %j
	%16 = add %Nat32 %15, 1
	store %Nat32 %16, ptr %j
	br label %6
17:
	; break_2
	%18 = load %Nat32, ptr %i
	%19 = add %Nat32 %18, 1
	store %Nat32 %19, ptr %i
	br label %1
20:
	; break_1
	%21 = call %Int (ptr, ...) @printf(ptr @.str7)
	ret void
}

<template>
    <NAppShell>
        <NAppShellHeader>
            <NGroup align="center" gap="sm">
                <NNavLink icon="lucide:house" to="/">
                    Главная
                </NNavLink>
                <NNavLink icon="lucide:triangle-alert" to="/errors">
                    Ошибки
                </NNavLink>
                <NNavLink icon="lucide:anvil" to="/commands" >
                    Команды
                </NNavLink>
            </NGroup>
        </NAppShellHeader>
        <NAppShellMain>
            <slot />
        </NAppShellMain>
    </NAppShell>
</template>
